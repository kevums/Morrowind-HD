# WP-020 OpenMW Endian Audit

Upstream commit: `f4bec41444214a7903bebd178389ca22ca13f646`
Tree state: `clean`
Source files scanned: 2614
Regex review candidates: 217

The automated matches are review candidates, not automatic defect claims. The manual table records the first
confirmed boundaries that must be converted or fixture-tested before their PS3 runtime paths are enabled.

## Candidate counts

| Category | Count |
|---|---:|
| `native_object_memcpy` | 42 |
| `packed_layout` | 74 |
| `typed_buffer_alias` | 32 |
| `typed_stream_io` | 69 |

## Manual classifications

| Boundary | Classification | Evidence | Finding |
|---|---|---|---|
| ESM3/ESP and save input | `blocking_conversion` | `components/esm3/esmreader.hpp:328` | getT/getExact reads arithmetic and enum storage directly with no endian conversion. |
| ESM3/save output | `blocking_conversion` | `components/esm3/esmwriter.hpp:162` | writeT emits host object representation directly. |
| ESM4 plugin input | `blocking_conversion` | `components/esm4/reader.hpp:230` | templated scalar reads use host object representation directly. |
| TES3 BSA index input/output | `blocking_conversion` | `components/bsa/bsafile.cpp:253` | index arrays and hashes are read/written as native typed storage. |
| compressed BSA input | `blocking_conversion` | `components/bsa/compressedbsafile.cpp:57` | a complete header struct and later integer fields are read directly. |
| LZ4 wrapper/cache framing | `blocking_conversion` | `components/misc/compression.cpp:23` | the prefix is host-native size_t, so both width and byte order are host-dependent. |
| NIF typed input | `endian_aware_verify_with_fixture` | `components/nif/nifstream.hpp:50` | typed arithmetic buffers explicitly swap on big-endian hosts. |
| generic binary serialization input | `endian_aware_verify_with_fixture` | `components/serialization/binaryreader.hpp:46` | arithmetic values are converted from canonical little-endian storage. |
| generic binary serialization output | `endian_aware_verify_with_fixture` | `components/serialization/binarywriter.hpp:83` | arithmetic values are converted to canonical little-endian storage. |
| Lua serialization | `endian_aware_verify_with_fixture` | `components/lua/serialization.cpp:49` | primitive serialization explicitly uses little-endian conversion. |

## First conversion gates

1. Route ESM3/ESM4 scalar reads and ESM3 writes through explicit little-endian primitives.
2. Convert TES3 BSA and compressed-BSA headers, offsets, counts, and hashes field by field.
3. Replace the LZ4 wrapper's native `size_t` prefix with a versioned fixed-width cache header.
4. Run format-specific native, forced-big, and later real-PS3 semantic fixtures before enabling each path.
5. Treat RSX/SPU structures as separate explicit boundaries; this audit does not declare GPU or mailbox layout safe.

## Candidate appendix

- `typed_stream_io` `apps/components_tests/bsa/testbsafile.cpp:62` — `stream.write(reinterpret_cast<const char*>(&value.mHeader), sizeof(value.mHeader));`
- `typed_stream_io` `apps/components_tests/bsa/testbsafile.cpp:65` — `stream.write(reinterpret_cast<const char*>(value.mOffsets.data()), value.mOffsets.size() * sizeof(std::uint32_t));`
- `typed_stream_io` `apps/components_tests/bsa/testbsafile.cpp:72` — `stream.write(reinterpret_cast<const char*>(&hash), sizeof(BSAFile::Hash));`
- `typed_stream_io` `apps/components_tests/bsa/testcompressedbsafile.cpp:46` — `stream.write(reinterpret_cast<const char*>(&value.mHeader), sizeof(value.mHeader));`
- `typed_stream_io` `apps/components_tests/bsa/testcompressedbsafile.cpp:50` — `stream.write(reinterpret_cast<const char*>(&folder.mHash), sizeof(folder.mHash));`
- `typed_stream_io` `apps/components_tests/bsa/testcompressedbsafile.cpp:51` — `stream.write(reinterpret_cast<const char*>(&folder.mCount), sizeof(folder.mCount));`
- `typed_stream_io` `apps/components_tests/bsa/testcompressedbsafile.cpp:52` — `stream.write(reinterpret_cast<const char*>(&folder.mOffset), sizeof(folder.mOffset));`
- `typed_stream_io` `apps/components_tests/bsa/testcompressedbsafile.cpp:59` — `stream.write(reinterpret_cast<const char*>(&folderNameSize), sizeof(folderNameSize));`
- `typed_stream_io` `apps/components_tests/bsa/testcompressedbsafile.cpp:65` — `stream.write(reinterpret_cast<const char*>(&file.mHash), sizeof(file.mHash));`
- `typed_stream_io` `apps/components_tests/bsa/testcompressedbsafile.cpp:66` — `stream.write(reinterpret_cast<const char*>(&file.mSize), sizeof(file.mSize));`
- `typed_stream_io` `apps/components_tests/bsa/testcompressedbsafile.cpp:67` — `stream.write(reinterpret_cast<const char*>(&file.mOffset), sizeof(file.mOffset));`
- `native_object_memcpy` `apps/components_tests/lua/testserialization.cpp:236` — `std::memcpy(&t, binaryData.data(), sizeof(t));`
- `native_object_memcpy` `apps/components_tests/lua/testserialization.cpp:248` — `std::memcpy(&t, binaryData.data(), sizeof(t));`
- `native_object_memcpy` `apps/components_tests/misc/compression.cpp:19` — `std::memcpy(&size, compressed.data(), sizeof(size));`
- `native_object_memcpy` `apps/components_tests/misc/testendianness.cpp:106` — `memcpy(&number, &original, sizeof(original));`
- `native_object_memcpy` `apps/components_tests/misc/testendianness.cpp:119` — `memcpy(&number, &original, sizeof(original));`
- `typed_stream_io` `apps/components_tests/nif/testphysics.cpp:15` — `stream.write(reinterpret_cast<const char*>(&value), sizeof(value));`
- `typed_stream_io` `apps/components_tests/nif/testphysics.cpp:20` — `stream.write(reinterpret_cast<const char*>(&value), sizeof(value));`
- `typed_stream_io` `apps/components_tests/nif/testphysics.cpp:25` — `stream.write(reinterpret_cast<const char*>(&value), sizeof(value));`
- `typed_stream_io` `apps/components_tests/nif/testphysics.cpp:49` — `stream.write(reinterpret_cast<const char*>(&value), sizeof(value));`
- `native_object_memcpy` `apps/components_tests/serialization/binaryreader.cpp:22` — `std::memcpy(data.data(), &value, sizeof(value));`
- `native_object_memcpy` `apps/components_tests/serialization/binaryreader.cpp:34` — `std::memcpy(data.data(), &count, sizeof(count));`
- `native_object_memcpy` `apps/components_tests/serialization/binaryreader.cpp:36` — `std::memcpy(data.data() + sizeof(count), &value1, sizeof(std::uint32_t));`
- `native_object_memcpy` `apps/components_tests/serialization/binaryreader.cpp:38` — `std::memcpy(data.data() + sizeof(count) + sizeof(std::uint32_t), &value2, sizeof(std::uint32_t));`
- `native_object_memcpy` `apps/components_tests/serialization/binaryreader.cpp:40` — `std::memcpy(data.data() + sizeof(count) + 2 * sizeof(std::uint32_t), &value3, sizeof(std::uint32_t));`
- `native_object_memcpy` `apps/launcher/utils/openalutil.cpp:45` — `memcpy(&alcGetStringiSOFT, &funcPtr, sizeof(funcPtr));`
- `typed_buffer_alias` `apps/openmw/mwgui/dialogue.cpp:742` — `reinterpret_cast<Link*>(link)->activated();`
- `typed_buffer_alias` `apps/openmw/mwgui/journalwindow.cpp:125` — `const MWDialogue::Topic& topic = *reinterpret_cast<const MWDialogue::Topic*>(linkId);`
- `typed_buffer_alias` `apps/openmw/mwgui/spellview.cpp:160` — `Gui::SharedStateButton* nameButton = reinterpret_cast<Gui::SharedStateButton*>(line.mLeftWidget);`
- `typed_buffer_alias` `apps/openmw/mwgui/spellview.cpp:181` — `Gui::SharedStateButton* costButton = reinterpret_cast<Gui::SharedStateButton*>(line.mRightWidget);`
- `native_object_memcpy` `apps/openmw/mwlua/objectbindings.cpp:89` — `std::memcpy(esmPos.pos, &pos, sizeof(osg::Vec3f));`
- `native_object_memcpy` `apps/openmw/mwlua/objectbindings.cpp:90` — `std::memcpy(esmPos.rot, &rot, sizeof(osg::Vec3f));`
- `typed_buffer_alias` `apps/openmw/mwrender/localmap.cpp:468` — `= reinterpret_cast<const uint32_t*>(segment.mFogOfWarImage->data())[texV * sFogOfWarResolution + texU];`
- `typed_buffer_alias` `apps/openmw/mwrender/localmap.cpp:536` — `std::uint32_t* data = reinterpret_cast<std::uint32_t*>(segment.mFogOfWarImage->data());`
- `typed_buffer_alias` `apps/openmw/mwsound/loudness.cpp:35` — `value = *reinterpret_cast<const int16_t*>(&mQueue[sample * advance]);`
- `typed_buffer_alias` `apps/openmw/mwsound/loudness.cpp:40` — `value = *reinterpret_cast<const float*>(&mQueue[sample * advance]);`
- `native_object_memcpy` `apps/openmw/mwsound/openaloutput.cpp:63` — `memcpy(&dest, &src, sizeof(src));`
- `typed_buffer_alias` `apps/openmw/mwsound/openaloutput.cpp:1389` — `OpenAL_SoundStream* stream = reinterpret_cast<OpenAL_SoundStream*>(sound->mHandle);`
- `typed_buffer_alias` `apps/openmw/mwsound/openaloutput.cpp:1411` — `OpenAL_SoundStream* stream = reinterpret_cast<OpenAL_SoundStream*>(sound->mHandle);`
- `typed_buffer_alias` `apps/openmw/mwsound/openaloutput.cpp:1419` — `OpenAL_SoundStream* stream = reinterpret_cast<OpenAL_SoundStream*>(sound->mHandle);`
- `typed_buffer_alias` `apps/openmw/mwsound/openaloutput.cpp:1428` — `OpenAL_SoundStream* stream = reinterpret_cast<OpenAL_SoundStream*>(sound->mHandle);`
- `typed_buffer_alias` `apps/openmw/mwsound/openaloutput.cpp:1437` — `OpenAL_SoundStream* stream = reinterpret_cast<OpenAL_SoundStream*>(sound->mHandle);`
- `typed_buffer_alias` `apps/openmw/mwsound/openaloutput.cpp:1446` — `OpenAL_SoundStream* stream = reinterpret_cast<OpenAL_SoundStream*>(sound->mHandle);`
- `typed_buffer_alias` `apps/openmw/mwsound/openaloutput.cpp:1491` — `alSourcei(reinterpret_cast<OpenAL_SoundStream*>(sound->mHandle)->mSource, AL_DIRECT_FILTER,`
- `typed_buffer_alias` `apps/openmw/mwsound/openaloutput.cpp:1520` — `OpenAL_SoundStream* stream = reinterpret_cast<OpenAL_SoundStream*>(sound->mHandle);`
- `typed_buffer_alias` `apps/openmw/mwsound/openaloutput.cpp:1575` — `OpenAL_SoundStream* stream = reinterpret_cast<OpenAL_SoundStream*>(sound->mHandle);`
- `native_object_memcpy` `apps/openmw/mwworld/worldimp.cpp:990` — `std::memcpy(pos.pos, &position, sizeof(osg::Vec3f));`
- `typed_stream_io` `components/bgsm/stream.hpp:25` — `pIStream->read(reinterpret_cast<char*>(dest), numInstances * sizeof(T));`
- `typed_stream_io` `components/bsa/ba2dx10file.cpp:32` — `in.read(reinterpret_cast<char*>(&nameHash), sizeof(uint32_t));`
- `typed_stream_io` `components/bsa/ba2dx10file.cpp:33` — `in.read(reinterpret_cast<char*>(&extHash), sizeof(uint32_t));`
- `typed_stream_io` `components/bsa/ba2dx10file.cpp:34` — `in.read(reinterpret_cast<char*>(&dirHash), sizeof(uint32_t));`
- `typed_stream_io` `components/bsa/ba2dx10file.cpp:38` — `in.read(reinterpret_cast<char*>(&unknown), sizeof(uint8_t));`
- `typed_stream_io` `components/bsa/ba2dx10file.cpp:41` — `in.read(reinterpret_cast<char*>(&nbChunks), sizeof(uint8_t));`
- `typed_stream_io` `components/bsa/ba2dx10file.cpp:46` — `in.read(reinterpret_cast<char*>(&chunkHeaderSize), sizeof(uint16_t));`
- `typed_stream_io` `components/bsa/ba2dx10file.cpp:50` — `in.read(reinterpret_cast<char*>(&file.height), sizeof(uint16_t));`
- `typed_stream_io` `components/bsa/ba2dx10file.cpp:51` — `in.read(reinterpret_cast<char*>(&file.width), sizeof(uint16_t));`
- `typed_stream_io` `components/bsa/ba2dx10file.cpp:52` — `in.read(reinterpret_cast<char*>(&file.numMips), sizeof(uint8_t));`
- `typed_stream_io` `components/bsa/ba2dx10file.cpp:53` — `in.read(reinterpret_cast<char*>(&file.DXGIFormat), sizeof(uint8_t));`
- `typed_stream_io` `components/bsa/ba2dx10file.cpp:54` — `in.read(reinterpret_cast<char*>(&file.cubeMaps), sizeof(uint16_t));`
- `typed_stream_io` `components/bsa/ba2dx10file.cpp:57` — `in.read(reinterpret_cast<char*>(&texture.offset), sizeof(int64_t));`
- `typed_stream_io` `components/bsa/ba2dx10file.cpp:58` — `in.read(reinterpret_cast<char*>(&texture.packedSize), sizeof(uint32_t));`
- `typed_stream_io` `components/bsa/ba2dx10file.cpp:59` — `in.read(reinterpret_cast<char*>(&texture.size), sizeof(uint32_t));`
- `typed_stream_io` `components/bsa/ba2dx10file.cpp:60` — `in.read(reinterpret_cast<char*>(&texture.startMip), sizeof(uint16_t));`
- `typed_stream_io` `components/bsa/ba2dx10file.cpp:61` — `in.read(reinterpret_cast<char*>(&texture.endMip), sizeof(uint16_t));`
- `typed_stream_io` `components/bsa/ba2dx10file.cpp:63` — `in.read(reinterpret_cast<char*>(&baadfood), sizeof(uint32_t));`
- `typed_stream_io` `components/bsa/ba2dx10file.cpp:129` — `input.read(reinterpret_cast<char*>(&fileNameSize), sizeof(uint16_t));`
- `packed_layout` `components/bsa/ba2dx10file.cpp:167` — `#pragma pack(push)`
- `packed_layout` `components/bsa/ba2dx10file.cpp:168` — `#pragma pack(1)`
- `packed_layout` `components/bsa/ba2dx10file.cpp:205` — `#pragma pack(pop)`
- `native_object_memcpy` `components/bsa/ba2dx10file.cpp:616` — `buff = (char*)std::memcpy(buff, &dds, sizeof(uint32_t)) + sizeof(uint32_t);`
- `typed_stream_io` `components/bsa/ba2gnrlfile.cpp:45` — `in.read(reinterpret_cast<char*>(&nameHash), sizeof(uint32_t));`
- `typed_stream_io` `components/bsa/ba2gnrlfile.cpp:46` — `in.read(reinterpret_cast<char*>(&extHash), sizeof(uint32_t));`
- `typed_stream_io` `components/bsa/ba2gnrlfile.cpp:47` — `in.read(reinterpret_cast<char*>(&dirHash), sizeof(uint32_t));`
- `typed_stream_io` `components/bsa/ba2gnrlfile.cpp:51` — `in.read(reinterpret_cast<char*>(&unknown), sizeof(uint32_t));`
- `typed_stream_io` `components/bsa/ba2gnrlfile.cpp:52` — `in.read(reinterpret_cast<char*>(&file.offset), sizeof(int64_t));`
- `typed_stream_io` `components/bsa/ba2gnrlfile.cpp:53` — `in.read(reinterpret_cast<char*>(&file.packedSize), sizeof(uint32_t));`
- `typed_stream_io` `components/bsa/ba2gnrlfile.cpp:54` — `in.read(reinterpret_cast<char*>(&file.size), sizeof(uint32_t));`
- `typed_stream_io` `components/bsa/ba2gnrlfile.cpp:57` — `in.read(reinterpret_cast<char*>(&baadfood), sizeof(uint32_t));`
- `typed_stream_io` `components/bsa/ba2gnrlfile.cpp:120` — `input.read(reinterpret_cast<char*>(&fileNameSize), sizeof(uint16_t));`
- `typed_stream_io` `components/bsa/bsafile.cpp:253` — `output.write(reinterpret_cast<char*>(offsets.data()), sizeof(uint32_t) * offsets.size());`
- `typed_stream_io` `components/bsa/bsafile.cpp:256` — `output.write(reinterpret_cast<char*>(hashes.data()), sizeof(Hash) * hashes.size());`
- `typed_stream_io` `components/bsa/bsafile.cpp:364` — `input.read(reinterpret_cast<char*>(head), sizeof(head));`
- `packed_layout` `components/bsa/bsafile.hpp:54` — `#pragma pack(push)`
- `packed_layout` `components/bsa/bsafile.hpp:55` — `#pragma pack(1)`
- `packed_layout` `components/bsa/bsafile.hpp:61` — `#pragma pack(pop)`
- `typed_stream_io` `components/bsa/compressedbsafile.cpp:57` — `input.read(reinterpret_cast<char*>(&mHeader), sizeof(mHeader));`
- `typed_stream_io` `components/bsa/compressedbsafile.cpp:281` — `streamPtr->read(reinterpret_cast<char*>(&resultSize), sizeof(uint32_t));`
- `typed_buffer_alias` `components/crashcatcher/windowscrashcatcher.cpp:129` — `mShm = reinterpret_cast<CrashSHM*>(MapViewOfFile(mShmHandle, FILE_MAP_ALL_ACCESS, 0, 0, sizeof(CrashSHM)));`
- `typed_buffer_alias` `components/crashcatcher/windowscrashmonitor.cpp:42` — `mShm = reinterpret_cast<CrashSHM*>(MapViewOfFile(mShmHandle, FILE_MAP_ALL_ACCESS, 0, 0, sizeof(CrashSHM)));`
- `typed_buffer_alias` `components/detournavigator/generatenavmeshtile.cpp:90` — `const dtMeshHeader& header = *reinterpret_cast<dtMeshHeader*>(tileData.mValue.get());`
- `typed_buffer_alias` `components/detournavigator/generatenavmeshtile.cpp:117` — `const dtMeshHeader& header = *reinterpret_cast<dtMeshHeader*>(tileData.mValue.get());`
- `typed_buffer_alias` `components/detournavigator/navmeshtileview.cpp:60` — `const dtMeshHeader* header = reinterpret_cast<const dtMeshHeader*>(data);`
- `typed_buffer_alias` `components/detournavigator/recastallocutils.hpp:19` — `return reinterpret_cast<BufferType*>(static_cast<std::size_t*>(ptr) + 1);`
- `typed_buffer_alias` `components/detournavigator/recastallocutils.hpp:49` — `return reinterpret_cast<void*>(static_cast<std::size_t*>(ptr) + 2);`
- `typed_buffer_alias` `components/detournavigator/recastallocutils.hpp:54` — `return reinterpret_cast<BufferType*>(static_cast<std::size_t*>(dataPtr) - 1);`
- `packed_layout` `components/esm/common.hpp:9` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm/common.hpp:21` — `#pragma pack(pop)`
- `typed_stream_io` `components/esm/format.cpp:29` — `stream.read(reinterpret_cast<char*>(&format), sizeof(format));`
- `native_object_memcpy` `components/esm/format.cpp:40` — `std::memcpy(&format, value.data(), sizeof(std::uint32_t));`
- `native_object_memcpy` `components/esm/formid.hpp:56` — `memcpy(&s, &formId, sizeof(ESM::FormId));`
- `native_object_memcpy` `components/esm/indexrefid.cpp:14` — `std::memcpy(result.data(), &mRecordType, sizeof(mRecordType));`
- `native_object_memcpy` `components/esm/indexrefid.cpp:26` — `std::memcpy(result.data() + indexRefIdPrefix.size(), &mRecordType, sizeof(mRecordType));`
- `native_object_memcpy` `components/esm/refid.cpp:188` — `std::memcpy(result.data(), &mValue, sizeof(mValue));`
- `native_object_memcpy` `components/esm/refid.cpp:197` — `std::memcpy(&result.mValue, value.data(), sizeof(result.mValue));`
- `native_object_memcpy` `components/esm/refid.cpp:225` — `std::memcpy(&recordType, value.data() + indexRefIdPrefix.size(), sizeof(recordType));`
- `typed_stream_io` `components/esm3/esmwriter.cpp:200` — `write(reinterpret_cast<const char*>(&rec.size), sizeof(uint32_t));`
- `typed_stream_io` `components/esm3/esmwriter.hpp:162` — `write(reinterpret_cast<const char*>(&data), sizeof(T));`
- `typed_stream_io` `components/esm3/esmwriter.hpp:168` — `write(reinterpret_cast<const char*>(data), size * sizeof(T));`
- `packed_layout` `components/esm4/actor.hpp:36` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/actor.hpp:132` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/effect.hpp:36` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/effect.hpp:53` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/inventory.hpp:36` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/inventory.hpp:52` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/lighting.hpp:34` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/lighting.hpp:78` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadalch.hpp:45` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadalch.hpp:59` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadaloc.hpp:42` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadaloc.hpp:52` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadarmo.hpp:142` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadarmo.hpp:150` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadbptd.hpp:44` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadbptd.hpp:97` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadclot.hpp:43` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadclot.hpp:49` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadcrea.hpp:94` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadcrea.hpp:107` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadeyes.hpp:43` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadeyes.hpp:48` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadflor.hpp:43` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadflor.hpp:59` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadgras.hpp:43` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadgras.hpp:77` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadhair.hpp:43` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadhair.hpp:48` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadingr.hpp:45` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadingr.hpp:57` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadkeym.hpp:43` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadkeym.hpp:49` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadland.hpp:67` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadland.hpp:99` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadmisc.hpp:43` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadmisc.hpp:49` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadnavi.hpp:47` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadnavi.hpp:60` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadnavm.hpp:46` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadnavm.hpp:72` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadnpc.hpp:133` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadnpc.hpp:174` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadpack.hpp:44` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadpack.hpp:89` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadpgrd.hpp:44` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadpgrd.hpp:68` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadqust.hpp:43` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadqust.hpp:51` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadrace.hpp:46` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadrace.hpp:51` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadregn.hpp:56` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadregn.hpp:71` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadroad.hpp:44` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadroad.hpp:69` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadslgm.hpp:43` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadslgm.hpp:49` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadsndr.hpp:42` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadsndr.hpp:58` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadsoun.hpp:55` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadsoun.hpp:81` — `#pragma pack(pop)`
- `packed_layout` `components/esm4/loadtes4.hpp:42` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/loadtes4.hpp:49` — `#pragma pack(pop)`
- `typed_stream_io` `components/esm4/reader.cpp:197` — `mStream->read((char*)&subRecName, sizeof(subRecName));`
- `typed_stream_io` `components/esm4/reader.cpp:382` — `stream.read(reinterpret_cast<char*>(&numEntries), sizeof(numEntries));`
- `typed_stream_io` `components/esm4/reader.cpp:385` — `stream.read(reinterpret_cast<char*>(&dataSize), sizeof(dataSize));`
- `typed_stream_io` `components/esm4/reader.cpp:402` — `stream.read(reinterpret_cast<char*>(&string.mStringId), sizeof(string.mStringId));`
- `typed_stream_io` `components/esm4/reader.cpp:403` — `stream.read(reinterpret_cast<char*>(&string.mOffset), sizeof(string.mOffset));`
- `typed_stream_io` `components/esm4/reader.cpp:460` — `stream.read(reinterpret_cast<char*>(&size), sizeof(size));`
- `typed_stream_io` `components/esm4/reader.cpp:532` — `mStream->read(reinterpret_cast<char*>(&uncompressedSize), sizeof(std::uint32_t));`
- `packed_layout` `components/esm4/reader.hpp:52` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/reader.hpp:97` — `#pragma pack(pop)`
- `typed_stream_io` `components/esm4/reader.hpp:230` — `mStream->read((char*)&t, sizeof(T));`
- `typed_stream_io` `components/esm4/reader.hpp:239` — `mStream->read((char*)&t, sizeof(T));`
- `packed_layout` `components/esm4/script.hpp:322` — `#pragma pack(push, 1)`
- `packed_layout` `components/esm4/script.hpp:355` — `#pragma pack(pop)`
- `typed_stream_io` `components/fontloader/fontloader.cpp:413` — `stream.read(reinterpret_cast<char*>(&fontSize), sizeof(fontSize));`
- `typed_stream_io` `components/fontloader/fontloader.cpp:418` — `stream.read(reinterpret_cast<char*>(&one), sizeof(one));`
- `typed_stream_io` `components/fontloader/fontloader.cpp:425` — `stream.read(reinterpret_cast<char*>(&one), sizeof(one));`
- `typed_stream_io` `components/fontloader/fontloader.cpp:438` — `stream.read((char*)data, sizeof(data));`
- `typed_stream_io` `components/fontloader/fontloader.cpp:452` — `bitmapFile->read(reinterpret_cast<char*>(&width), sizeof(int));`
- `typed_stream_io` `components/fontloader/fontloader.cpp:455` — `bitmapFile->read(reinterpret_cast<char*>(&height), sizeof(int));`
- `typed_buffer_alias` `components/lua/luastate.cpp:69` — `(void)lua_getallocf(state, reinterpret_cast<void**>(&self));`
- `typed_buffer_alias` `components/lua/luastate.hpp:261` — `(void)lua_getallocf(fn.lua_state(), reinterpret_cast<void**>(&luaState));`
- `native_object_memcpy` `components/lua/serialization.cpp:59` — `std::memcpy(&v, binaryData.data(), sizeof(T));`
- `native_object_memcpy` `components/lua/serialization.cpp:129` — `std::memcpy(&refnum, data.data(), sizeof(ESM::RefNum));`
- `native_object_memcpy` `components/misc/compression.cpp:23` — `std::memcpy(result.data(), &originalSize, sizeof(originalSize));`
- `native_object_memcpy` `components/misc/compression.cpp:31` — `std::memcpy(&originalSize, data.data(), sizeof(originalSize));`
- `native_object_memcpy` `components/misc/endianness.hpp:21` — `std::memcpy(&v16, &v, sizeof(T));`
- `native_object_memcpy` `components/misc/endianness.hpp:23` — `std::memcpy(&v, &v16, sizeof(T));`
- `native_object_memcpy` `components/misc/endianness.hpp:28` — `std::memcpy(&v32, &v, sizeof(T));`
- `native_object_memcpy` `components/misc/endianness.hpp:30` — `std::memcpy(&v, &v32, sizeof(T));`
- `native_object_memcpy` `components/misc/endianness.hpp:35` — `std::memcpy(&v64, &v, sizeof(T));`
- `native_object_memcpy` `components/misc/endianness.hpp:39` — `std::memcpy(&v, &v64, sizeof(T));`
- `typed_buffer_alias` `components/misc/strings/conversion.hpp:43` — `return reinterpret_cast<const char8_t*>(`
- `typed_buffer_alias` `components/misc/strings/conversion.hpp:49` — `return reinterpret_cast<char8_t*>(str); // Undefined behavior if the contents of "char" aren't UTF8 or ASCII.`
- `typed_buffer_alias` `components/nif/nifstream.cpp:35` — `Nif::readDynamicBufferOfType(stream, reinterpret_cast<elementType*>(dest), size * numElements);`
- `typed_buffer_alias` `components/nif/nifstream.cpp:125` — `readBufferOfType<9>(mStream, reinterpret_cast<float*>(&mat.mValues));`
- `typed_stream_io` `components/nif/nifstream.hpp:46` — `pIStream->read((char*)dest, numInstances * sizeof(T));`
- `typed_stream_io` `components/nif/nifstream.hpp:67` — `pIStream->read((char*)dest, numInstances * sizeof(T));`
- `native_object_memcpy` `components/nifosg/nifloader.cpp:1715` — `std::memcpy(&result, &bits, sizeof(float));`
- `native_object_memcpy` `components/nifosg/nifloader.cpp:2035` — `memcpy(pixel, &palette[index], sizeof(unsigned char) * numChannels);`
- `typed_buffer_alias` `components/platform/filestdio.cpp:18` — `return reinterpret_cast<FILE*>(static_cast<intptr_t>(handle));`
- `native_object_memcpy` `components/sceneutil/lightmanager.cpp:113` — `std::memcpy(&(*mData)[getOffset(index, Diffuse)], &packedColor, sizeof(unsigned int));`
- `native_object_memcpy` `components/sceneutil/lightmanager.cpp:114` — `std::memcpy(&(*mData)[getOffset(index, DiffuseSign)], &signBit, sizeof(unsigned int));`
- `native_object_memcpy` `components/sceneutil/lightmanager.cpp:120` — `std::memcpy(&(*mData)[getOffset(index, Ambient)], &packed, sizeof(unsigned int));`
- `native_object_memcpy` `components/sceneutil/lightmanager.cpp:126` — `std::memcpy(&(*mData)[getOffset(index, Specular)], &packed, sizeof(unsigned int));`
- `native_object_memcpy` `components/serialization/binaryreader.hpp:44` — `std::memcpy(&value, mPos, sizeof(T));`
- `native_object_memcpy` `components/serialization/binarywriter.hpp:84` — `std::memcpy(mDest, &coverted, sizeof(T));`
- `native_object_memcpy` `components/std140/ubo.hpp:147` — `std::memcpy(buffer.data() + offset, &v.mValue, sizeof(v.mValue));`
