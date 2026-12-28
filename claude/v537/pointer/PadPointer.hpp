#pragma once
#include <cstdlib>

namespace OpenMWPS3::Input
{
    // Claude (5.37): the left stick's pointer in every window of the game. Message boxes, resting, travel, training, spells, repair,
    // level up and a few more start with the D-pad's highlight and took no pointer from a pad. The stick now brings it up there as
    // well, Cross clicks where it stands, and the D-pad puts it away again. Until the stick is pushed nothing is different.
    // The rule for all of them: while the pointer can be seen, Cross clicks there; while it cannot, Cross means what is lit.
    struct PadPointer
    {
        static constexpr int Push = 9000;     // raw, of 32767: brings the pointer up; a worn stick at rest stays below
        static constexpr float Turn = .0004f; // the wand moved on purpose: 2 % of the picture, squared (as in MainMenuPointer)

        int device = -1, deviceID = 1;
        int x = 0, y = 0;             // last raw values of the left stick
        const void* seen = nullptr;   // the window of the last stick event
        const void* place = nullptr;  // what was open in the last frame
        const void* window = nullptr; // here the stick has brought the pointer up
        const void* under = nullptr;  // the window that the visible pointer was last seen over
        const void* keptAt = nullptr; // the window where it stayed after a button
        int settle = 0;
        bool held = false;            // pushed since before this window opened, or since the D-pad was used
        bool kept = false;
        bool enabled = true;          // whether the stick moved the pointer in the last frame
        bool waitingClick = false;    // Cross went down at the pointer while a question waited in a loop of its own
        bool taken = false, wandKnown = false;
        float wandX = 0.f, wandY = 0.f;

        bool pushed() const { return std::abs(x) >= Push || std::abs(y) >= Push; }
        bool on(const void* top) const { return top && window == top; }

        // A new value of the left stick. top: the window it goes to, null in the world and in the main menu, which has its own.
        void axis(const void* top, int source, bool vertical, int value)
        {
            if (source != device)
            {
                device = source;
                x = y = 0;
                held = false;
            }
            if (top != seen)
            {
                seen = top;
                held = pushed();
            }
            (vertical ? y : x) = value;
            if (!pushed())
                held = false;
            else if (!held && top)
                window = top;
        }

        // The D-pad was used: the highlight counts until the stick has been let go and pushed again.
        void off()
        {
            window = nullptr;
            held = pushed();
            settle = 3;
        }

        // A button was pressed while the pointer could be seen, and it stays as long as this window does.
        void keep(const void* where)
        {
            kept = true;
            keptAt = where;
        }

        // Once a frame. where: the window that is open, null in the world. True: another one than the pointer was kept for.
        bool left(const void* where)
        {
            if (where != place)
            {
                place = where;
                held = pushed();
            }
            if (window && window != where)
                window = nullptr;
            if (!kept || where == keptAt)
                return false;
            kept = false;
            return true;
        }

        // Once a frame while the pointer can be seen. True: it is left over from another window and this one starts with its
        // highlight, so it has to go. The last movement of the stick can still arrive two frames later.
        bool leftOver(const void* top, bool allowed)
        {
            if (top != under)
            {
                under = top;
                settle = 3;
            }
            if (settle == 0)
                return false;
            --settle;
            return top && !allowed && !on(top);
        }

        // The scripts switch the pointer on when they see the stick pushed; the push itself was dropped until then. True: hand it on.
        bool resume(bool enabledNow)
        {
            const bool turned = enabledNow && !enabled;
            enabled = enabledNow;
            return turned && pushed();
        }

        // Whether the wand places the pointer. It always does, unless a DualShock 3 beside it has taken the pointer with its stick;
        // the wand has it back when it is moved on purpose or a button of it is pressed.
        bool wand(bool ready, float atX, float atY, bool press)
        {
            if (!taken)
                return true;
            if (!ready)
            {
                wandKnown = false;
                return false;
            }
            if (!wandKnown)
            {
                wandKnown = true;
                wandX = atX;
                wandY = atY;
            }
            const float dx = atX - wandX, dy = atY - wandY;
            if (!press && dx * dx + dy * dy < Turn)
                return false;
            taken = wandKnown = false;
            return true;
        }
    };

    PadPointer& padPointer() noexcept;
}
