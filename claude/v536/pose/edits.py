"""Text changes of the three units about people drawn from storage (skinning, resource sink, scene). See README.md."""


def once(text, old, new):
    assert text.count(old) == 1, (text.count(old), old[:90])
    return text.replace(old, new)


NEAR = '''                const bool near = !distant && poseNearEnabled() && part.poseable && part.rigCount != 0 && !part.heads;
'''
WHY = NEAR + '''                if (!distant && !mObject)
                {
                    // Claude 5.36: why a group of a nearby person is not renewed, for the counters below.
                    ++Ps3NearWhy::sAsked;
                    if (hold)
                        ++Ps3NearWhy::sHold;
                    else if (part.rigCount == 0)
                        ++Ps3NearWhy::sNoRigs;
                    else if (part.heads)
                        ++Ps3NearWhy::sHeads;
                    else if (!part.poseable)
                        ++Ps3NearWhy::sGivenUp;
                    else if (entry.state != Registry::Retained)
                        ++Ps3NearWhy::sNotStored;
                    else if (retained.frame - part.poseBlockedFrame <= 2U)
                        ++Ps3NearWhy::sBlocked;
                    else if (retained.frame - part.recordedFrame >= 24U + (part.slot & 15U))
                        ++Ps3NearWhy::sExpired;
                    if (Ps3NearWhy::names() && part.rigCount != 0 && (part.heads || !part.poseable) && !part.nearSaid)
                    {
                        part.nearSaid = true;
                        reportNear(part);
                    }
                }
'''
TOTALS = '''    // Claude 5.36: the groups of nearby people by what became of them (x10 a frame in the NEAR_WHY line).
    struct Ps3NearWhy
    {
        inline static std::uint32_t sAsked = 0, sHold = 0, sNoRigs = 0, sHeads = 0, sGivenUp = 0, sNotStored = 0, sBlocked = 0,
            sExpired = 0;
        static bool names()
        {
            static const bool on = ps3ConfigSwitch("/dev_hdd0/game/OMWP00010/USRDIR/config/near-names");
            return on;
        }
    };

'''
REPORT = '''        // Test only (config/near-names): which group of a nearby person has to take the ordinary path.
        void reportNear(const Part& part) const
        {
            static unsigned reports = 0;
            if (reports >= 90)
                return;
            ++reports;
            std::string text;
            for (const Item& item : mItems)
                if (item.kind == Leaf && item.part >= 0 && &mParts[static_cast<std::size_t>(item.part)] == &part
                    && text.size() < 400)
                {
                    text += std::string(" ") + item.node->className() + ":" + item.node->getName();
                    for (std::int32_t above = item.parent; above >= 0 && text.size() < 400; above = mItems[above].parent)
                        text += "<" + mItems[above].node->getName() + (mItems[above].owns ? "*" : "");
                }
            std::printf("OPENMW_PS3_CLAUDE_NEAR_NOT n=%u heads=%d poseable=%d refused=%u rigs=%u on=[%s]%s\\n", reports, part.heads ? 1 : 0,
                part.poseable ? 1 : 0, static_cast<unsigned>(part.refused), static_cast<unsigned>(part.rigCount),
                part.owner >= 0 ? mItems[static_cast<std::size_t>(part.owner)].node->getName().c_str() : "-", text.c_str());
            std::fflush(stdout);
        }

'''


def scene_counters(text):
    """Counters only: the NEAR_WHY line beside ACTOR_CULL, and names with config/near-names."""
    text = once(text, '    struct Ps3ActorFlatTotals\n    {\n', TOTALS + '    struct Ps3ActorFlatTotals\n    {\n')
    text = once(text, NEAR, WHY)
    text = once(text, '            std::uint32_t nextPose = 0;\n        };\n', '            std::uint32_t nextPose = 0;\n            bool nearSaid = false;\n        };\n')
    text = once(text, '        // As Ps3RetainedProbe: the setting nearest to the piece counts.\n', REPORT + '        // As Ps3RetainedProbe: the setting nearest to the piece counts.\n')
    line = '''            char claudeWhy[260];
            std::snprintf(claudeWhy, sizeof(claudeWhy), "OPENMW_PS3_CLAUDE_NEAR_WHY frame=%u asked_x10=%u hold_x10=%u no_rigs_x10=%u heads_x10=%u "
                "given_up_x10=%u not_stored_x10=%u blocked_x10=%u expired_x10=%u\\n", frame, Ps3NearWhy::sAsked * 10U / frames,
                Ps3NearWhy::sHold * 10U / frames, Ps3NearWhy::sNoRigs * 10U / frames, Ps3NearWhy::sHeads * 10U / frames,
                Ps3NearWhy::sGivenUp * 10U / frames, Ps3NearWhy::sNotStored * 10U / frames, Ps3NearWhy::sBlocked * 10U / frames,
                Ps3NearWhy::sExpired * 10U / frames);
            Ps3NearWhy::sAsked = Ps3NearWhy::sHold = Ps3NearWhy::sNoRigs = Ps3NearWhy::sHeads = Ps3NearWhy::sGivenUp = 0;
            Ps3NearWhy::sNotStored = Ps3NearWhy::sBlocked = Ps3NearWhy::sExpired = 0;
'''
    text = once(text, '            Ps3RigCullTotals::sTicks = 0;\n            Ps3RigCullTotals::sVisits = 0;\n            std::printf("%s", line);\n',
                '            Ps3RigCullTotals::sTicks = 0;\n            Ps3RigCullTotals::sVisits = 0;\n' + line + '            std::printf("%s", line);\n')
    return once(text, '''                    std::fputs(line, file);
                    std::fclose(file);
                    ++lines;
''', '''                    std::fputs(line, file);
                    std::fputs(claudeWhy, file);
                    std::fclose(file);
                    ++lines;
''')


SKIN = ('a pose refresh says why it was refused, a refusal that may pass (queue full, last pose missed) is told apart from one that '
        'stays, the queue holds 256 meshes a frame (64), and 256 meshes whose pose did not arrive are remembered (32)')


def skin(text):
    """riggeometry.cpp: answers 2 = never, 5 = not in this frame (+ 16 times the reason); claudePoseWhy counts the reasons."""
    text = once(text, 'const void* claudePoseQueue[64] = {};', 'const void* claudePoseQueue[256] = {};')
    text = once(text, 'const void* claudePoseMissed[32] = {};', 'const void* claudePoseMissed[256] = {};')
    text = once(text, '    unsigned claudePoseMissedCount = 0;\n', '''    unsigned claudePoseMissedCount = 0;
    // Claude 5.36: how many meshes a frame may ask (config/pose-queue-64: 64), and refusals by reason: 0 more than one
    // primitive set, 1 the last pose did not reach video memory, 2 no skeleton, 3 not drawn yet, 4 tangents, 5 queue full.
    unsigned claudePoseLimit = 256;
    unsigned claudePoseWhy[6] = {};
''')
    text = once(text, '''            if (mSourceGeometry && mSourceGeometry->getNumPrimitiveSets() != 1)
                return;
''', '''            if (mSourceGeometry && mSourceGeometry->getNumPrimitiveSets() != 1)
            {
                ++claudePoseWhy[0];
                return;
            }
''')
    text = once(text, '''                    claudePoseMissed[missed] = claudePoseMissed[--claudePoseMissedCount];
                    return;
''', '''                    claudePoseMissed[missed] = claudePoseMissed[--claudePoseMissedCount];
                    ++claudePoseWhy[1];
                    claudePoseOnly = 5 | 1 << 4;
                    return;
''')
    return once(text, '''            if (!mSkeleton || mLastFrameNumber == 0 || !getGeometry(mLastFrameNumber) || mSourceTangents != nullptr
                || claudePoseCount >= 64U)
                return;
''', '''            if (!mSkeleton || mLastFrameNumber == 0 || !getGeometry(mLastFrameNumber) || mSourceTangents != nullptr)
            {
                const int reason = !mSkeleton ? 2 : mSourceTangents != nullptr ? 4 : 3;
                ++claudePoseWhy[reason];
                claudePoseOnly = 2 | reason << 4;
                return;
            }
            if (claudePoseCount >= claudePoseLimit)
            {
                ++claudePoseWhy[5];
                claudePoseOnly = 5 | 5 << 4;
                return;
            }
''')


SINK = ('the queue of pose refreshes holds 256 meshes a frame (64), 256 meshes whose pose did not arrive are remembered (32), 512 '
        'meshes may have a second buffer (256: the console reached it and refused 141 refreshes in one 5.34 session), and the table '
        'that remembers where a mesh stands has 2,048 places (512), so that a crowd does not have to search for it')


def sink(text):
    text = once(text, 'extern "C" const void* claudePoseQueue[64];', 'extern "C" const void* claudePoseQueue[256];')
    text = once(text, 'extern "C" const void* claudePoseMissed[32];', 'extern "C" const void* claudePoseMissed[256];')
    text = once(text, 'if (claudePoseMissedCount < 32U)', 'if (claudePoseMissedCount < 256U)')
    text = once(text, 'claudePoseMissed[oldest++ & 31U] = positions;', 'claudePoseMissed[oldest++ & 255U] = positions;')
    text = once(text, 'MaxTwins = 256, MaxTwinBytes = 8U << 20; // v4.96 (was 32, 4 MiB)', 'MaxTwins = 512, MaxTwinBytes = 8U << 20; // v5.36 (was 256)')
    text = once(text, 'static std::uint16_t hints[512];', 'static std::uint16_t hints[2048];')
    text = once(text, '* 0x9e3779b1U >> 23U & 511U;', '* 0x9e3779b1U >> 21U & 2047U;')
    return once(text, 'const unsigned count = std::min(claudePoseCount, 64U);', 'const unsigned count = std::min(claudePoseCount, 256U);')


def scene_reasons(text):
    """The reasons of the skinning code beside NEAR_WHY (needs skin())."""
    text = once(text, 'extern "C" int claudePoseOnly; // v4.96: 1 asks a RigGeometry for its pose only; 2 refused, 3 done, 4 unchanged\n',
                'extern "C" int claudePoseOnly; // v4.96: 1 asks a RigGeometry for its pose only; 2 refused, 3 done, 4 unchanged, 5 not in this frame (2 and 5: + 16 x reason)\n'
                'extern "C" unsigned claudePoseLimit;\nextern "C" unsigned claudePoseWhy[6];\n')
    text = once(text, 'char claudeWhy[260];', 'char claudeWhy[420];')
    text = once(text, '"given_up_x10=%u not_stored_x10=%u blocked_x10=%u expired_x10=%u\\n", frame,',
                '"given_up_x10=%u not_stored_x10=%u blocked_x10=%u expired_x10=%u no_sets=%u no_missed=%u no_skeleton=%u no_frame=%u '
                'no_tangents=%u no_full=%u\\n", frame,')
    text = once(text, 'Ps3NearWhy::sBlocked * 10U / frames,\n                Ps3NearWhy::sExpired * 10U / frames);\n',
                'Ps3NearWhy::sBlocked * 10U / frames,\n                Ps3NearWhy::sExpired * 10U / frames, claudePoseWhy[0], claudePoseWhy[1], '
                'claudePoseWhy[2], claudePoseWhy[3], claudePoseWhy[4],\n                claudePoseWhy[5]);\n'
                '            std::fill(std::begin(claudePoseWhy), std::end(claudePoseWhy), 0U);\n')
    return text


RULES = '''        // Claude 5.36: config/pose-queue-64 brings back the old rules (64 meshes a frame, a group refused twelve times is
        // given up for good); config/pose-queue-test (test only) leaves room for 12 meshes a frame.
        static bool poseRules()
        {
            static const bool renewed = [] {
                if (ps3ConfigSwitch("/dev_hdd0/game/OMWP00010/USRDIR/config/pose-queue-64"))
                {
                    claudePoseLimit = 64;
                    return false;
                }
                if (ps3ConfigSwitch("/dev_hdd0/game/OMWP00010/USRDIR/config/pose-queue-test"))
                    claudePoseLimit = 12;
                return true;
            }();
            return renewed;
        }

'''
SAY = '''        // Which group of a person cannot be redrawn from storage, once each (24 a session; 400 with config/near-names).
        void reportNear(Part& part, int answer, const osg::Node* rig = nullptr)
        {
            static unsigned reports = 0;
            static std::array<std::uint32_t, 400> known {};
            if (part.nearSaid || reports >= (Ps3NearWhy::names() ? known.size() : 24U))
                return;
            part.nearSaid = true;
            std::string text;
            for (const Item& item : mItems)
                if (item.kind == Leaf && item.part >= 0 && &mParts[static_cast<std::size_t>(item.part)] == &part
                    && text.size() < 300)
                {
                    text += std::string(" ") + (item.skinned ? "" : "rigid:") + item.node->getName();
                    for (std::int32_t above = item.parent; above >= 0 && text.size() < 300 && above != part.owner;
                         above = mItems[above].parent)
                        text += "<" + mItems[above].node->getName();
                }
            std::uint32_t hash = 2166136261U;
            for (const char letter : text)
                hash = (hash ^ static_cast<unsigned char>(letter)) * 16777619U;
            for (unsigned at = 0; at < reports; ++at)
                if (known[at] == hash)
                    return;
            known[reports++] = hash;
            char head[240];
            std::snprintf(head, sizeof(head), "OPENMW_PS3_CLAUDE_NEAR_NOT n=%u why=%s reason=%d by=%.40s heads=%d refused=%u waited=%u rigs=%u object=%d on=[",
                reports, (answer & 15) == 1 ? "unasked" : (answer & 15) == 2 ? "never" : (answer & 15) == 5 ? "waited" : part.heads ? "heads" : "many",
                answer >> 4,
                rig != nullptr ? rig->getName().c_str() : "-", part.heads ? 1 : 0, static_cast<unsigned>(part.refused), static_cast<unsigned>(part.waited),
                static_cast<unsigned>(part.rigCount), mObject ? 1 : 0);
            const std::string line = head
                + (part.owner >= 0 ? mItems[static_cast<std::size_t>(part.owner)].node->getName() : std::string("-")) + "]" + text + "\\n";
            if (Ps3NearWhy::sText.size() + line.size() < 3000)
                Ps3NearWhy::sText += line; // written with the next report of the sweep file
            if (Ps3NearWhy::names())
            {
                std::printf("%s", line.c_str());
                std::fflush(stdout);
            }
        }

'''


def scene_rules(text):
    """What a refused pose means (needs skin(), scene_counters() and scene_reasons())."""
    text = once(text, '            bool nearSaid = false;\n        };\n', '''            bool nearSaid = false;
            // Claude 5.36: refusals in a row that may pass, and the frame on which the group was given up (0: never).
            std::uint8_t waited = 0;
            std::uint32_t gaveUp = 0;
        };
''')
    text = once(text, REPORT, RULES + SAY)
    text = once(text, '''                    if (Ps3NearWhy::names() && part.rigCount != 0 && (part.heads || !part.poseable) && !part.nearSaid)
                    {
                        part.nearSaid = true;
                        reportNear(part);
                    }
''', '''                    if (part.rigCount != 0 && (part.heads || !part.poseable) && !part.nearSaid)
                        reportNear(part, 0);
''')
    text = once(text, '''            sExpired = 0;
        static bool names()''', '''            sExpired = 0, sGaveUp = 0, sRetried = 0;
        inline static std::string sText;
        static bool names()''')
    text = once(text, '''            } claudePoseTime;
            for (std::uint8_t at = 0; at < part.rigCount; ++at)
''', '''            } claudePoseTime;
            const bool claudeRules = poseRules();
            for (std::uint8_t at = 0; at < part.rigCount; ++at)
''')
    text = once(text, '''                    ++Ps3PoseTotals::sRefused;
                    if (++part.refused >= 12)
                        part.poseable = false;
                    return false;
''', '''                    ++Ps3PoseTotals::sRefused;
                    // Claude 5.36: a mesh that only cannot be renewed in this frame (no room, or its last pose did not arrive)
                    // is no reason to give the group up; one that is given up gets another try later (see prepare).
                    if ((answer & 15) == 5 && claudeRules ? ++part.waited >= 60 : ++part.refused >= 12)
                    {
                        part.poseable = false;
                        part.gaveUp = std::max(OpenMWPS3::Renderer::retainedStatics.frame, 1U);
                        ++Ps3NearWhy::sGaveUp;
                        reportNear(part, answer, mItems[part.rigs[at]].node.get());
                    }
                    return false;
''')
    text = once(text, '''            if (part.refused != 0 && (OpenMWPS3::Renderer::retainedStatics.frame & 63U) == 0)
''', '''            part.waited = 0;
            if (part.refused != 0 && (OpenMWPS3::Renderer::retainedStatics.frame & 63U) == 0)
''')
    text = once(text, '''            part.skip = part.learning = false;
            if (!part.eligible)
                return;
            if (part.skin && skinFollowers())
''', '''            part.skip = part.learning = false;
            if (!part.eligible)
                return;
            // Claude 5.36: another try for a group that was given up (about once a minute, three refusals end it).
            if (!part.poseable && part.gaveUp != 0 && retained.frame - part.gaveUp >= 1200U && poseRules())
            {
                part.poseable = true;
                part.gaveUp = 0;
                part.refused = 9;
                part.waited = 0;
                ++Ps3NearWhy::sRetried;
            }
            if (part.skin && skinFollowers())
''')
    text = once(text, 'no_tangents=%u no_full=%u\\n", frame,', 'no_tangents=%u no_full=%u gave_up=%u retried=%u\\n", frame,')
    text = once(text, '''                claudePoseWhy[5]);
''', '''                claudePoseWhy[5], Ps3NearWhy::sGaveUp, Ps3NearWhy::sRetried);
            Ps3NearWhy::sGaveUp = Ps3NearWhy::sRetried = 0;
''')
    return once(text, '''                    std::fputs(claudeWhy, file);
''', '''                    std::fputs(claudeWhy, file);
                    if (!Ps3NearWhy::sText.empty())
                    {
                        std::fputs(Ps3NearWhy::sText.c_str(), file);
                        Ps3NearWhy::sText.clear();
                    }
''')


def scene_pieces(text):
    """Creatures of more than 16 skinned pieces (kwama, dremora, scamps, pack guars: 9 of 89 models) are redrawn from storage
    as well; the renderer stores groups of up to 48 (RetainedSkinLimit). Needs scene_rules()."""
    text = once(text, '            std::array<std::uint16_t, 16> rigs {};\n', '            std::vector<std::uint16_t> rigs;\n')
    return once(text, '''                    else if (part.rigCount < part.rigs.size() && index <= 0xffffU)
                        part.rigs[part.rigCount++] = static_cast<std::uint16_t>(index);
''', '''                    else if (part.rigCount < (poseRules() ? 48U : 16U) && index <= 0xffffU)
                    {
                        // Claude 5.36: 16 was too few for some creatures; the renderer stores up to 48 pieces.
                        part.rigs.push_back(static_cast<std::uint16_t>(index));
                        ++part.rigCount;
                    }
''')
