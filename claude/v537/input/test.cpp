// Host test of WandMenuButtons.hpp: fixed sequences and 200,000 random frames against a plain model.
#include "WandMenuButtons.hpp"
#include <cstdio>
#include <cstdlib>
#include <random>
using W = OpenMWPS3::Input::WandMenuButtons;
static void require(bool ok, const char* what) { if (!ok) { std::printf("FAILED %s\n", what); std::exit(1); } }
int main()
{
    {
        W w; auto e = w.update(W::Square, true);
        require(!e.press && !e.release, "held while the window opens");
        e = w.update(0, true); require(!e.press && !e.release, "let go");
        e = w.update(W::Square, true); require(e.press == W::Square && !e.release, "pressed");
        e = w.update(W::Square, true); require(!e.press && !e.release, "still held");
        e = w.update(W::Square | W::Select, true); require(e.press == W::Select && !e.release, "a second one");
        e = w.update(W::Square, false); require(!e.press && e.release == (W::Square | W::Select), "the window closes");
        e = w.update(W::Square, true); require(!e.press && !e.release, "held over to the next window");
        e = w.update(W::Triangle, true); require(e.press == W::Triangle, "another button meanwhile");
    }
    std::mt19937 random(5);
    unsigned long presses = 0;
    for (int round = 0; round < 200; ++round)
    {
        W w; bool sent[3] {}, up[3] {};
        for (int i = 0; i < 1000; ++i)
        {
            const bool open = random() % 8 != 0; const unsigned down = random() & random() & 7;
            const auto e = w.update(down, open);
            for (int b = 0; b < 3; ++b)
            {
                const bool is = down >> b & 1;
                if (!open) up[b] = false; else if (!is) up[b] = true;
                const bool want = open && is && up[b];
                require((e.press >> b & 1) == unsigned(want && !sent[b]) && (e.release >> b & 1) == unsigned(!want && sent[b]), "model");
                sent[b] = want; presses += e.press >> b & 1;
            }
        }
    }
    std::printf("wand buttons: passed, %lu presses\n", presses);
}
