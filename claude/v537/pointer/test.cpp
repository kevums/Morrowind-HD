// Host test of PadPointer.hpp: the sequences the menus go through, and random input against the rules it has to keep.
#include "PadPointer.hpp"
#include <cstdio>
#include <random>
using P = OpenMWPS3::Input::PadPointer;
static void require(bool ok, const char* what) { if (!ok) { std::printf("FAILED %s\n", what); std::exit(1); } }
int main()
{
    int a = 0, b = 0, c = 0; // three windows
    {
        P p;
        p.axis(&a, 1, false, 3000); require(!p.on(&a), "a worn stick at rest brings nothing up");
        p.axis(&a, 1, false, 12000); require(p.on(&a) && !p.on(&b), "a push does, in this window");
        p.axis(&a, 1, false, 500); require(p.on(&a), "it stays when the stick is let go");
        p.off(); require(!p.on(&a), "the D-pad puts it away");
        p.axis(&a, 1, true, -9000); require(p.on(&a), "the next push brings it back");
    }
    {
        P p; // walking into a box with the stick held
        p.axis(nullptr, 1, true, -32768);
        p.axis(&a, 1, true, -32000); require(!p.on(&a), "still held from walking");
        p.axis(&a, 1, true, -20000); require(!p.on(&a), "moves, but was never let go");
        p.axis(&a, 1, true, 100); require(!p.on(&a), "let go");
        p.axis(&a, 1, true, 15000); require(p.on(&a), "pushed again");
        p.off(); p.axis(&a, 1, true, 16000); require(!p.on(&a), "D-pad while the stick is held");
        p.axis(&a, 1, true, 0); p.axis(&a, 1, false, 20000); require(p.on(&a), "and a new push");
    }
    {
        P p; // a click that closes window a and opens b
        p.axis(&a, 1, false, 20000); p.axis(&a, 1, false, 0);
        p.keep(&a); require(!p.left(&a), "stays in its window"); require(p.on(&a), "still there");
        require(p.left(&b), "gone with it"); require(!p.on(&a), "and not back on its own"); require(!p.left(&b), "said once");
        p.keep(&b); require(p.left(nullptr), "back in the world");
        p.axis(&a, 1, false, 20000); p.left(&a); require(p.on(&a), "a pushed"); p.left(nullptr); p.left(&a);
        p.axis(&a, 1, false, 21000); require(!p.on(&a), "closed and opened again with the stick held");
    }
    {
        P p; // moved in a, then b opens by itself; the last movement arrives two frames late
        require(!p.leftOver(&a, true), "a window that takes pointers");
        require(p.leftOver(&b, false), "b starts with its highlight"); require(p.leftOver(&b, false) && p.leftOver(&b, false), "late movement");
        require(!p.leftOver(&b, false), "a mouse may show it again");
        p.axis(&b, 1, false, 20000); require(p.on(&b) && !p.leftOver(&b, false), "the stick brings it up there");
        p.off(); require(p.leftOver(&b, false), "D-pad, and a late movement"); require(!p.leftOver(&c, true), "c takes pointers");
        require(!p.leftOver(nullptr, true), "none");
    }
    {
        P p; // the scripts switch the pointer on after the push
        require(!p.resume(true), "on from the start"); require(!p.resume(false), "off");
        p.axis(nullptr, 1, false, 30000); require(p.resume(true), "the push is handed on"); require(!p.resume(true), "once");
        p.resume(false); p.axis(nullptr, 1, false, 0); require(!p.resume(true), "nothing to hand on");
    }
    {
        P p; // the wand beside a DualShock 3
        require(p.wand(true, .5f, .5f, false) && p.wand(true, .5f, .5f, false) && p.wand(false, 0, 0, false), "no pad: always the wand's");
        p.taken = true; require(!p.wand(true, .5f, .5f, false) && !p.wand(true, .51f, .5f, false), "a resting wand leaves it");
        require(p.wand(true, .53f, .5f, false) && !p.taken, "moved on purpose"); require(p.wand(true, .53f, .5f, false), "and has it");
        p.taken = true; p.wand(true, .1f, .1f, false); require(p.wand(true, .1f, .1f, true), "its button takes it back");
        p.taken = true; p.wand(true, .1f, .1f, false); require(!p.wand(false, 0, 0, false) && !p.wand(true, .9f, .9f, false), "lost and found elsewhere");
    }
    std::mt19937 random(7);
    unsigned long shown = 0, hidden = 0;
    const void* windows[] = { nullptr, &a, &b, &c }; // b and c start with their highlight
    for (int round = 0; round < 400; ++round)
    {
        P p; const void* where = nullptr; bool released = true, brought = false; int x = 0, y = 0;
        for (int i = 0; i < 1000; ++i)
        {
            if (random() % 20 == 0)
            {
                const void* next = windows[random() % 4];
                if (next != where) { brought = false; released = std::abs(x) < P::Push && std::abs(y) < P::Push; }
                where = next;
                p.left(where);
            }
            const unsigned what = random() % 8;
            if (what < 4)
            {
                const bool vertical = random() & 1; const int value = int(random() % 65535) - 32767;
                const int kind = random() % 3; const int v = kind == 0 ? 0 : kind == 1 ? value / 8 : value;
                (vertical ? y : x) = v;
                p.axis(where, 1, vertical, v);
                const bool out = std::abs(x) >= P::Push || std::abs(y) >= P::Push;
                if (!out) released = true; else if (released && where) brought = true;
            }
            else if (what == 4) { p.off(); brought = false; released = std::abs(x) < P::Push && std::abs(y) < P::Push; }
            else if (what == 5) p.keep(where);
            p.left(where);
            if (where == &b || where == &c)
            {
                require(p.on(where) == brought, "the pointer is up exactly when a new push has brought it up");
                (brought ? shown : hidden)++;
                if (brought) require(!p.leftOver(where, false), "never taken away while it is in use");
            }
        }
    }
    std::printf("pad pointer: passed, %lu frames with it, %lu without\n", shown, hidden);
}
