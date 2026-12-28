#pragma once

namespace OpenMWPS3::Input
{
    /// Square, Triangle and Select of the wand in the scripts' windows (5.37): which of them went down or came up.
    /// A button that is already down when the window opens counts only after it was up once.
    class WandMenuButtons
    {
        unsigned mSent = 0, mBlocked = All;

    public:
        enum : unsigned { Square = 1, Triangle = 2, Select = 4, All = 7 };
        struct Edges { unsigned press = 0, release = 0; };

        Edges update(unsigned down, bool open)
        {
            if (!open)
                mBlocked = All, down = 0;
            else
                mBlocked &= down;
            const unsigned now = down & ~mBlocked;
            const Edges result { now & ~mSent, mSent & ~now };
            mSent = now;
            return result;
        }
    };
}
