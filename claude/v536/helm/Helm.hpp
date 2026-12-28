#include <atomic>
#include <cstdio>

#ifndef OPENMW_PS3_HELM_ORIGINAL
#define OPENMW_PS3_HELM_ORIGINAL "/dev_hdd0/game/OMWP00010/USRDIR/config/helm-look-original"
#endif

namespace OpenMWPS3::HelmInput
{
    // Claim once per synchronized frame. Publish a single, consumable packet.
    // Native input is the only writer between route and turnMoveCamera.
    enum : unsigned { View = 1, Cruise = 2, Navigation = 4, Claim = 8, Move = 16, Level = 32 };
    inline std::atomic<unsigned> packet{0};
    static_assert(std::atomic<unsigned>::is_always_lock_free && sizeof(unsigned) == 4);

    // Claude v5.36: with the switch file the pilot's input goes the way of 5.34, where the motion controller does not
    // turn the view on a boat. The file is looked for once.
    inline bool original()
    {
        static const bool on = [] {
            std::FILE* const file = std::fopen(OPENMW_PS3_HELM_ORIGINAL, "rb");
            if (file != nullptr)
                std::fclose(file);
            return file != nullptr;
        }();
        return on;
    }

    inline bool claimed() { return !original() && packet.load(std::memory_order_acquire) == Claim; }

    inline unsigned poll(bool piloting)
    {
        const unsigned prev = packet.exchange(piloting ? unsigned(Claim) : 0u, std::memory_order_acq_rel);
        if (original())
            return piloting ? prev & (View | Cruise | Navigation) : 0u;
        return piloting && (prev & Move) ? prev : 0u;
    }

    inline bool route(bool ready, bool navigation, bool view, bool sneak, bool level)
    {
        if (original())
        {
            unsigned current = packet.load(std::memory_order_acquire);
            if (!(current & Claim))
            {
                if (current)
                    packet.compare_exchange_strong(current, 0u, std::memory_order_acq_rel);
                return false;
            }
            unsigned value = 0;
            if (ready)
            {
                if (view) value |= View;
                if (navigation)
                {
                    value |= Navigation;
                    if (sneak) value |= Cruise;
                }
            }
            unsigned claim = Claim;
            return packet.compare_exchange_strong(claim, value, std::memory_order_acq_rel) && ready;
        }
        unsigned next = ready ? unsigned(Move) : 0u;
        if (ready)
        {
            if (view) next |= View;
            if (level) next |= Level;
            if (navigation)
            {
                next |= Navigation;
                if (sneak) next |= Cruise;
            }
        }
        unsigned current = packet.load(std::memory_order_acquire);
        if (current == 0) return false;
        const unsigned send = current == Claim ? next : 0u;
        return packet.compare_exchange_strong(current, send, std::memory_order_acq_rel) && send != 0;
    }

    // Signed 13-bit deltas in radians. The caller has already checked
    // finiteness and clamped yaw to pi and pitch to pi/2.
    inline unsigned encode(float x)
    {
        return unsigned(int(x + (x < 0.f ? -0.5f : 0.5f))) & 8191u;
    }
    inline bool turn(float yaw, float pitch)
    {
        unsigned value = packet.load(std::memory_order_acquire);
        if (!(value & Move)) return false;
        const unsigned next = (value & 63u) | (encode(yaw * 1280.f) << 6) | (encode(pitch * 2560.f) << 19);
        return packet.compare_exchange_strong(value, next, std::memory_order_acq_rel);
    }
}
