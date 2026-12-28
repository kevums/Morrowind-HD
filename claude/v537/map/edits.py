"""Text changes of the small-map fix (5.37). See README.md in this folder."""

SWITCH = '/dev_hdd0/game/OMWP00010/USRDIR/config/local-map-original'


def once(text, old, new):
    assert text.count(old) == 1, (text.count(old), old[:90])
    return text.replace(old, new)


def resource_sink(text):
    """Component 438: says whether an object with an unknown shader was drawn after all, with the substitute (since v4.26)."""
    text = once(text, '''    void OsgNativeResourceSink::rejectProgram(
        const ResolvedDraw& draw, const ProgramMapping& mapping)
    {
        ++mStats.shaderRejections;
''', '''    // Claude 5.37: asked by the shader sink (OsgFiniteShaderSink.cpp) right after rejectProgram.
    bool claudeSubstituteDrawn = false;

    void OsgNativeResourceSink::rejectProgram(
        const ResolvedDraw& draw, const ProgramMapping& mapping)
    {
        ++mStats.shaderRejections;
''')
    return once(text, '''                refusedFallbackActive = true;
                emit(fallback, *world);
                refusedFallbackActive = false;
''', '''                refusedFallbackActive = true;
                const auto submitted = mStats.drawsSubmitted;
                claudeSubstituteDrawn = emit(fallback, *world) && mStats.drawsSubmitted != submitted;
                refusedFallbackActive = false;
''')


def shader_sink(text):
    """Component 436: an object that the substitute has drawn is no longer counted as left out.

    That count alone made the bridge throw away every small-map picture (and every picture of the inventory figure) with
    such an object in it; the map then took three new pictures every four seconds for as long as the player stayed."""
    text = once(text, '''    bool FiniteShaderDrawSink::emit(const ResolvedDraw& draw)
    {
''', '''    extern bool claudeSubstituteDrawn; // OsgNativeResourceSink.cpp

    namespace
    {
        // Claude 5.37: the old count with config/local-map-original.
        bool claudeCountsSubstitutes()
        {
            static const bool original = [] {
                std::FILE* const file = std::fopen("%s", "rb");
                if (file == nullptr)
                    return false;
                static_cast<void>(std::fclose(file));
                return true;
            }();
            return original;
        }
    }

    bool FiniteShaderDrawSink::emit(const ResolvedDraw& draw)
    {
''' % SWITCH)
    return once(text, '''            ++mStats.drawsSkipped;
            mDownstream.rejectProgram(draw, mLastProgramMapping);
            return true;
        }

        const bool untextured =''', '''            claudeSubstituteDrawn = false;
            mDownstream.rejectProgram(draw, mLastProgramMapping);
            if (!claudeSubstituteDrawn || claudeCountsSubstitutes())
                ++mStats.drawsSkipped;
            return true;
        }

        const bool untextured =''')


SINK438 = 'says whether an object with an unknown shader was drawn with the substitute (small-map fix, 5.37)'
SINK436 = 'an object drawn with the substitute no longer counts as left out: small-map pictures with such an object are kept ' \
          '(switch local-map-original)'

LOCAL_MAP = ('Small map (5.37): a picture that stays incomplete is shown as it is after five rounds of three pictures (3.75 s), '
             'and the retakes end. A picture with untouched pixels is taken a second time at once, and the fuller one counts. '
             'config/local-map-original brings the old rule back.')


def local_map(source, header):
    """Member 18: the old rule threw an incomplete picture away and took three new ones every four seconds without end.

    Something may only be late (a texture), so the first two rounds keep the old rule: seven pictures in the first second, and each
    of them asks for everything that is still missing."""
    header = once(header, "        void record(bool complete) { mComplete = mComplete && complete; }\n",
                  """        void record(bool complete) { mComplete = mComplete && complete; }
        // Claude 5.37: this round's three pictures count even with something left out, unless nothing is on them.
        void acceptIncomplete() { mAcceptsIncomplete = true; }
""")
    header = once(header, """            bool ready = false;
            if (drawing())
            {
                ready = mTargets->endLocalMap(mRequest,
                    {mImage->data(), mImage->getTotalSizeInBytes()},
                    mComplete && localMapPublicationState(*mTexture) == mPublication.get());
            }
""", """            bool ready = false;
            const bool incomplete = !mComplete && mAcceptsIncomplete;
            if (drawing())
            {
                ready = mTargets->endLocalMap(mRequest,
                    {mImage->data(), mImage->getTotalSizeInBytes()},
                    (mComplete || incomplete) && localMapPublicationState(*mTexture) == mPublication.get());
                if (ready && incomplete)
                {
                    const auto* const pixels = reinterpret_cast<const std::uint32_t*>(mImage->data());
                    const std::size_t count = mImage->getTotalSizeInBytes() / sizeof(std::uint32_t);
                    std::size_t same = 0;
                    while (same < count && pixels[same] == pixels[0])
                        ++same;
                    ready = same != count;
                }
            }
""")
    header = second_look(header)
    # Behind the last member, in its padding: the drawing bridge has inlined code for this class.
    header = once(header, "        bool mComplete = false;\n    };", "        bool mComplete = false;\n        bool mAcceptsIncomplete = false;\n    };")
    source = once(source, """                            rtt.mNativeMapCapture = OpenMWPS3::OSG::installLocalMapCapture(*camera, *rtt.mMapTexture);
                            rtt.setNodeMask(Mask_RenderToTexture);
""", """                            rtt.mNativeMapCapture = OpenMWPS3::OSG::installLocalMapCapture(*camera, *rtt.mMapTexture);
                            // Claude 5.37: from the third round on, about 0.8 s after the first.
                            if (rtt.mNativeMapCapture && rtt.mRetryDelay >= std::chrono::milliseconds(1000)
                                && !OpenMWPS3::OSG::claudeOriginalLocalMap())
                                rtt.mNativeMapCapture->acceptIncomplete();
                            rtt.setNodeMask(Mask_RenderToTexture);
""")
    return source, header


def second_look(header):
    """Whole objects were missing in some pictures although the game had drawn them (seen in RPCS3 only, `mapr-*`); the next
    picture was right in nearly every case. Land and sea cover a map outdoors, so a picture without an untouched pixel is
    complete and nothing changes. Any other is taken again on the next frame; the one with more on it counts."""
    header = once(header, """            OpenMWPS3::Diagnostic::SessionLog::sample("map_capture", "published,attempt,width,height",
                ready, mAttempts, mRequest.width, mRequest.height);
            mDrawing = false;
""", """            // Claude 5.37: the first picture waits with the publication record until the second one is there.
            bool again = false;
            if (!claudeOriginalLocalMap() && localMapPublicationState(*mTexture) == mPublication.get())
            {
                const osg::ref_ptr<osg::Image> held = dynamic_cast<osg::Image*>(mPublication->getUserData());
                if (ready || held)
                {
                    const std::size_t now = ready ? claudeUntouched(*mImage) : ~std::size_t(0);
                    const std::size_t before = held ? claudeUntouched(*held) : ~std::size_t(0);
                    again = mAttempts < 3 && (incomplete || (now != 0 && now != before));
                    if (again && now < before)
                        mPublication->setUserData(mImage.get());
                    else if (!again)
                    {
                        if (before < now)
                            mImage = held;
                        mPublication->setUserData(nullptr);
                        ready = true;
                    }
                }
            }
            // 2: a good picture that is compared with another one
            OpenMWPS3::Diagnostic::SessionLog::sample("map_capture", "published,attempt,width,height",
                again ? 2 : ready, mAttempts, mRequest.width, mRequest.height);
            ready = ready && !again;
            mDrawing = false;
""")
    header = once(header, """    private:
        void completeCapture(bool ready)
""", """    private:
        static std::size_t claudeUntouched(const osg::Image& image)
        {
            const unsigned char* const bytes = image.data();
            const std::size_t count = image.getTotalSizeInBytes() / 4;
            std::size_t found = 0;
            for (std::size_t i = 0; i < count; ++i)
            {
                std::uint32_t pixel;
                std::memcpy(&pixel, bytes + i * 4, 4);
                found += pixel == 0x000000ffU; // the clear colour, opaque black
            }
            return found;
        }

        void completeCapture(bool ready)
""")
    header = once(header, "#include <cstdio>\n", "#include <cstdint>\n#include <cstdio>\n#include <cstring>\n")
    return once(header, """    class LocalMapCapture final : public osg::Referenced
    {
""", """    // Claude 5.37: the old rules for the small map's pictures with this file.
    inline bool claudeOriginalLocalMap()
    {
        static const bool original = [] {
            std::FILE* const file = std::fopen("%s", "rb");
            if (file == nullptr)
                return false;
            static_cast<void>(std::fclose(file));
            return true;
        }();
        return original;
    }

    class LocalMapCapture final : public osg::Referenced
    {
""" % SWITCH)


SHOTS = 'DIAGNOSTIC, never for a package: every small-map picture eight times in a row, each saved raw under /dev_hdd0/tmp'


def shots(source, header):
    """Member 18, DIAGNOSTIC: eight pictures of the same view on consecutive frames, saved as claude-map-SERIAL-ATTEMPT.rgba."""
    header = once(header, '''            mDrawing = false;
            if (ready)
            {
''', '''            mDrawing = false;
            {
                static unsigned serials = 0;
                if (mSerial == 0)
                    mSerial = ++serials;
                char name[80];
                std::snprintf(name, sizeof(name), "/dev_hdd0/tmp/claude-map-%03u-%u.rgba", mSerial, mAttempts);
                std::printf("MAPRAW %u %u ready=%u complete=%u\\n", mSerial, mAttempts, ready ? 1U : 0U, mComplete ? 1U : 0U);
                if (std::FILE* const file = ready ? std::fopen(name, "wb") : nullptr)
                {
                    std::fwrite(mImage->data(), 1, mImage->getTotalSizeInBytes(), file);
                    static_cast<void>(std::fclose(file));
                }
            }
            if (ready && mAttempts >= 8)
            {
''')
    header = once(header, '            if (ready || mAttempts >= 3)\n', '            if (mAttempts >= 8)\n')
    header = once(header, '        bool mComplete = false;\n    };', '        bool mComplete = false;\n        unsigned mSerial = 0;\n    };')
    return source, header


def shots_slow(source, header):
    """Member 18, DIAGNOSTIC: as shots(), but from the fourth picture on 25 frames lie between two pictures."""
    source, header = shots(source, header)
    header = once(header, '            if (finished() || drawing()) return;\n', '''            if (finished() || drawing()) return;
            mSkip = mAttempts >= 3 && ++mWait % 25 != 0;
            if (mSkip) return;
''')
    header = once(header, '            if (finished()) return;\n            bool ready = false;\n',
                  '            if (finished() || mSkip) return;\n            bool ready = false;\n')
    header = once(header, '        unsigned mSerial = 0;\n    };', '        unsigned mSerial = 0;\n        unsigned mWait = 0;\n        bool mSkip = false;\n    };')
    return source, header
