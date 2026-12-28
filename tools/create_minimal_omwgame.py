#!/usr/bin/env python3
"""Create a deterministic OpenMW ESM3 engine-entry diagnostic master."""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
from dataclasses import dataclass
from pathlib import Path


RECORD_HEADER = struct.Struct("<4sIII")
SUBRECORD_HEADER = struct.Struct("<4sI")
HEDR_PREFIX = struct.Struct("<Ii")
HEDR_SUFFIX = struct.Struct("<i")
ESM_VERSION_130_BITS = 0x3FA66666
ESM_MASTER_TYPE = 1
AUTHOR_BYTES = 32
DESCRIPTION_BYTES = 256
HEDR_BYTES = 300
EXPECTED_FILE_BYTES = 324
CORE_GLOBALS = (
    ("gamehour", "f", 9.0),
    ("dayspassed", "l", 1.0),
    ("day", "l", 16.0),
    ("month", "l", 0.0),
    ("year", "l", 427.0),
    ("timescale", "f", 30.0),
)
EMPTY_CELL_GLOBALS = (("chargenstate", "l", -1.0),)
DIAGNOSTIC_CLASS_ID = "openmw_ps3_class"
DIAGNOSTIC_RACE_ID = "openmw_ps3_race"
DIAGNOSTIC_PLAYER_ID = "Player"
DIAGNOSTIC_CELL_NAME = "OpenMW PS3 Diagnostic Cell"
DIAGNOSTIC_STATIC_ID = "openmw_ps3_triangle"
DIAGNOSTIC_STATIC_MODEL = "openmw_ps3_triangle.nif"
DIAGNOSTIC_REFERENCE_POSITION = (0.0, 256.0, 64.0, 0.0, 0.0, 0.0)
DIAGNOSTIC_GMSTS = (
    ("fSwimHeightScale", 0.9),
    ("fStromWindSpeed", 0.7),
    ("fPCbaseMagickaMult", 1.0),
    ("fUnarmoredBase1", 0.1),
    ("fUnarmoredBase2", 0.065),
    ("fMessageTimePerChar", 0.1),
)
EMPTY_CELL_FLOAT_GMSTS = (
    ("fEncumbranceStrMult", 5.0),
    ("fMagicStartIconBlink", 3.0),
    ("fMinWalkSpeed", 100.0),
    ("fMaxWalkSpeed", 200.0),
    ("fEncumberedMoveEffect", 0.3),
    ("fSneakSpeedMultiplier", 0.75),
    ("fAthleticsRunBonus", 1.0),
    ("fBaseRunMultiplier", 1.75),
    ("fMinFlySpeed", 5.0),
    ("fMaxFlySpeed", 300.0),
    ("fSwimRunBase", 0.5),
    ("fSwimRunAthleticsMult", 0.1),
    ("fJumpEncumbranceBase", 0.5),
    ("fJumpEncumbranceMultiplier", 1.0),
    ("fJumpAcrobaticsBase", 128.0),
    ("fJumpAcroMultiplier", 4.0),
    ("fJumpRunMultiplier", 1.0),
    ("fWereWolfRunMult", 1.5),
    ("fKnockDownMult", 0.5),
    ("fCombatArmorMinMult", 0.25),
    ("fVanityDelay", 30.0),
    ("fFatigueBase", 1.25),
    ("fFatigueMult", 0.5),
    ("fJumpMoveBase", 0.5),
    ("fJumpMoveMult", 0.5),
    ("fHoldBreathTime", 20.0),
    ("fMiscSkillBonus", 1.25),
    ("fMinorSkillBonus", 1.0),
    ("fMajorSkillBonus", 0.75),
    ("fSpecialSkillBonus", 0.8),
)
EMPTY_CELL_INTEGER_GMSTS = (
    ("iMonthsToRespawn", 1),
    ("iKnockDownOddsMult", 50),
    ("iKnockDownOddsBase", 50),
    ("iMaxActivateDist", 192),
    ("i1stPersonSneakDelta", 10),
)
EMPTY_CELL_MAGIC_EFFECT_INDICES = (3, 45)  # Shield, Paralyze
DIAGNOSTIC_SKILL_COUNT = 27


@dataclass(frozen=True)
class MinimalOmwgame:
    version_bits: int
    file_type: int
    author: str
    description: str
    records: int
    globals: tuple[tuple[str, str, float], ...]
    class_id: str
    race_id: str
    player_id: str
    game_settings: tuple[tuple[str, float], ...]
    integer_game_settings: tuple[tuple[str, int], ...]
    skill_indices: tuple[int, ...]
    magic_effect_indices: tuple[int, ...]
    cell_name: str | None
    static_id: str | None
    static_model: str | None
    cell_reference_count: int
    cell_reference_position: tuple[float, float, float, float, float, float] | None


def fixed_utf8(value: str, size: int, field: str) -> bytes:
    encoded = value.encode("utf-8")
    if len(encoded) > size:
        raise ValueError(f"{field} exceeds {size} UTF-8 bytes")
    return encoded.ljust(size, b"\0")


def subrecord(name: bytes, payload: bytes) -> bytes:
    return SUBRECORD_HEADER.pack(name, len(payload)) + payload


def build_global(name: str, value_type: str, value: float) -> bytes:
    encoded_name = name.encode("ascii")
    if not encoded_name or b"\0" in encoded_name:
        raise ValueError("global name must be non-empty ASCII without NUL")
    if value_type not in ("s", "l", "f"):
        raise ValueError(f"unsupported global type: {value_type}")
    payload = b"".join(
        (
            subrecord(b"NAME", encoded_name + b"\0"),
            subrecord(b"FNAM", value_type.encode("ascii")),
            subrecord(b"FLTV", struct.pack("<f", value)),
        )
    )
    return RECORD_HEADER.pack(b"GLOB", len(payload), 0, 0) + payload


def build_class() -> bytes:
    cldt = struct.pack(
        "<15i",
        0,
        1,
        0,
        0,
        1,
        2,
        3,
        4,
        5,
        6,
        7,
        8,
        9,
        1,
        0,
    )
    payload = b"".join(
        (
            subrecord(b"NAME", DIAGNOSTIC_CLASS_ID.encode("ascii") + b"\0"),
            subrecord(b"CLDT", cldt),
        )
    )
    return RECORD_HEADER.pack(b"CLAS", len(payload), 0, 0) + payload


def build_race() -> bytes:
    race_data = struct.pack(
        "<30i4fi",
        *([-1, 0] * 7),
        *([40] * 16),
        1.0,
        1.0,
        1.0,
        1.0,
        1,
    )
    if len(race_data) != 140:
        raise AssertionError(f"RADT size drifted: {len(race_data)}")
    payload = b"".join(
        (
            subrecord(b"NAME", DIAGNOSTIC_RACE_ID.encode("ascii") + b"\0"),
            subrecord(b"RADT", race_data),
        )
    )
    return RECORD_HEADER.pack(b"RACE", len(payload), 0, 0) + payload


def build_player() -> bytes:
    npdt = struct.pack(
        "<h8B27Bx3H3Bxi",
        1,
        *([40] * 8),
        *([5] * 27),
        50,
        50,
        50,
        50,
        0,
        0,
        0,
    )
    if len(npdt) != 52:
        raise AssertionError(f"NPDT size drifted: {len(npdt)}")
    payload = b"".join(
        (
            subrecord(b"NAME", DIAGNOSTIC_PLAYER_ID.encode("ascii") + b"\0"),
            subrecord(b"FNAM", b"OpenMW PS3 Diagnostic\0"),
            subrecord(b"RNAM", DIAGNOSTIC_RACE_ID.encode("ascii") + b"\0"),
            subrecord(b"CNAM", DIAGNOSTIC_CLASS_ID.encode("ascii") + b"\0"),
            subrecord(b"NPDT", npdt),
            subrecord(b"FLAG", struct.pack("<i", 0x08)),
        )
    )
    return RECORD_HEADER.pack(b"NPC_", len(payload), 0, 0) + payload


def build_float_game_setting(name: str, value: float) -> bytes:
    payload = b"".join(
        (
            subrecord(b"NAME", name.encode("ascii") + b"\0"),
            subrecord(b"FLTV", struct.pack("<f", value)),
        )
    )
    return RECORD_HEADER.pack(b"GMST", len(payload), 0, 0) + payload


def build_integer_game_setting(name: str, value: int) -> bytes:
    payload = b"".join(
        (
            subrecord(b"NAME", name.encode("ascii") + b"\0"),
            subrecord(b"INTV", struct.pack("<i", value)),
        )
    )
    return RECORD_HEADER.pack(b"GMST", len(payload), 0, 0) + payload


def build_skill(index: int) -> bytes:
    specialization = 0 if index < 9 else 1 if index < 17 else 2
    skill_data = struct.pack("<ii4f", index % 8, specialization, 1.0, 1.0, 1.0, 1.0)
    payload = b"".join(
        (
            subrecord(b"INDX", struct.pack("<i", index)),
            subrecord(b"SKDT", skill_data),
        )
    )
    return RECORD_HEADER.pack(b"SKIL", len(payload), 0, 0) + payload


def build_magic_effect(index: int) -> bytes:
    medt = struct.pack(
        "<ifiiii3f",
        0,
        1.0,
        0,
        255,
        255,
        255,
        1.0,
        1.0,
        1.0,
    )
    if len(medt) != 36:
        raise AssertionError(f"MEDT size drifted: {len(medt)}")
    payload = b"".join(
        (
            subrecord(b"INDX", struct.pack("<i", index)),
            subrecord(b"MEDT", medt),
        )
    )
    return RECORD_HEADER.pack(b"MGEF", len(payload), 0, 0) + payload


def build_diagnostic_static() -> bytes:
    payload = b"".join(
        (
            subrecord(b"NAME", DIAGNOSTIC_STATIC_ID.encode("ascii") + b"\0"),
            subrecord(b"MODL", DIAGNOSTIC_STATIC_MODEL.encode("ascii") + b"\0"),
        )
    )
    return RECORD_HEADER.pack(b"STAT", len(payload), 0, 0) + payload


def build_empty_interior_cell(*, include_diagnostic_geometry: bool = False) -> bytes:
    parts = [
        subrecord(b"NAME", DIAGNOSTIC_CELL_NAME.encode("ascii") + b"\0"),
        subrecord(b"DATA", struct.pack("<iii", 0x01, 0, 0)),
    ]
    if include_diagnostic_geometry:
        parts.extend(
            (
                subrecord(b"FRMR", struct.pack("<I", 1)),
                subrecord(b"NAME", DIAGNOSTIC_STATIC_ID.encode("ascii") + b"\0"),
                subrecord(b"DATA", struct.pack("<6f", *DIAGNOSTIC_REFERENCE_POSITION)),
            )
        )
    payload = b"".join(parts)
    return RECORD_HEADER.pack(b"CELL", len(payload), 0, 0) + payload


def build_minimal_omwgame(
    author: str,
    description: str,
    *,
    include_empty_cell: bool = False,
    include_diagnostic_geometry: bool = False,
) -> bytes:
    if include_diagnostic_geometry and not include_empty_cell:
        raise ValueError("diagnostic geometry requires the optional interior cell")
    record_count = (
        len(CORE_GLOBALS)
        + len(EMPTY_CELL_GLOBALS) * int(include_empty_cell)
        + 3
        + len(DIAGNOSTIC_GMSTS)
        + len(EMPTY_CELL_FLOAT_GMSTS) * int(include_empty_cell)
        + len(EMPTY_CELL_INTEGER_GMSTS) * int(include_empty_cell)
        + len(EMPTY_CELL_MAGIC_EFFECT_INDICES) * int(include_empty_cell)
        + DIAGNOSTIC_SKILL_COUNT
        + int(include_diagnostic_geometry)
        + int(include_empty_cell)
    )
    hedr = b"".join(
        (
            HEDR_PREFIX.pack(ESM_VERSION_130_BITS, ESM_MASTER_TYPE),
            fixed_utf8(author, AUTHOR_BYTES, "author"),
            fixed_utf8(description, DESCRIPTION_BYTES, "description"),
            HEDR_SUFFIX.pack(record_count),
        )
    )
    if len(hedr) != HEDR_BYTES:
        raise AssertionError(f"HEDR size drifted: {len(hedr)}")
    payload = subrecord(b"HEDR", hedr)
    result = RECORD_HEADER.pack(b"TES3", len(payload), 0, 0) + payload
    result += b"".join(build_global(*global_value) for global_value in CORE_GLOBALS)
    if include_empty_cell:
        result += b"".join(
            build_global(*global_value) for global_value in EMPTY_CELL_GLOBALS
        )
    result += build_class()
    result += build_race()
    result += build_player()
    result += b"".join(build_float_game_setting(*gmst) for gmst in DIAGNOSTIC_GMSTS)
    if include_empty_cell:
        result += b"".join(
            build_float_game_setting(*gmst) for gmst in EMPTY_CELL_FLOAT_GMSTS
        )
    if include_empty_cell:
        result += b"".join(
            build_integer_game_setting(*gmst) for gmst in EMPTY_CELL_INTEGER_GMSTS
        )
    result += b"".join(build_skill(index) for index in range(DIAGNOSTIC_SKILL_COUNT))
    if include_empty_cell:
        result += b"".join(
            build_magic_effect(index) for index in EMPTY_CELL_MAGIC_EFFECT_INDICES
        )
    if include_diagnostic_geometry:
        result += build_diagnostic_static()
    if include_empty_cell:
        result += build_empty_interior_cell(
            include_diagnostic_geometry=include_diagnostic_geometry
        )
    return result


def parse_subrecord(data: bytes, offset: int, expected_name: bytes) -> tuple[bytes, int]:
    if offset + SUBRECORD_HEADER.size > len(data):
        raise ValueError(f"truncated {expected_name.decode('ascii')} subrecord header")
    name, size = SUBRECORD_HEADER.unpack_from(data, offset)
    offset += SUBRECORD_HEADER.size
    end = offset + size
    if name != expected_name or end > len(data):
        raise ValueError(f"invalid {expected_name.decode('ascii')} subrecord")
    return data[offset:end], end


def parse_minimal_omwgame(data: bytes) -> MinimalOmwgame:
    if len(data) < EXPECTED_FILE_BYTES:
        raise ValueError(
            f"minimal master must be at least {EXPECTED_FILE_BYTES} bytes: {len(data)}"
        )
    record_name, record_size, unused, flags = RECORD_HEADER.unpack_from(data, 0)
    if record_name != b"TES3" or record_size != HEDR_BYTES + SUBRECORD_HEADER.size:
        raise ValueError("invalid TES3 record header")
    if unused != 0 or flags != 0:
        raise ValueError("minimal TES3 header flags must be zero")
    hedr, offset = parse_subrecord(data, RECORD_HEADER.size, b"HEDR")
    if len(hedr) != HEDR_BYTES:
        raise ValueError("invalid HEDR subrecord")
    hedr_offset = 0
    version_bits, file_type = HEDR_PREFIX.unpack_from(hedr, hedr_offset)
    hedr_offset += HEDR_PREFIX.size
    author_data = hedr[hedr_offset : hedr_offset + AUTHOR_BYTES]
    hedr_offset += AUTHOR_BYTES
    description_data = hedr[hedr_offset : hedr_offset + DESCRIPTION_BYTES]
    hedr_offset += DESCRIPTION_BYTES
    (records,) = HEDR_SUFFIX.unpack_from(hedr, hedr_offset)
    try:
        author = author_data.rstrip(b"\0").decode("utf-8", "strict")
        description = description_data.rstrip(b"\0").decode("utf-8", "strict")
    except UnicodeDecodeError as error:
        raise ValueError("minimal master contains invalid UTF-8 metadata") from error
    globals_found: list[tuple[str, str, float]] = []
    class_id = ""
    race_id = ""
    player_id = ""
    game_settings: list[tuple[str, float]] = []
    integer_game_settings: list[tuple[str, int]] = []
    skill_indices: list[int] = []
    magic_effect_indices: list[int] = []
    cell_name: str | None = None
    static_id: str | None = None
    static_model: str | None = None
    cell_reference_count = 0
    cell_reference_position: (
        tuple[float, float, float, float, float, float] | None
    ) = None
    for _ in range(records):
        if offset + RECORD_HEADER.size > len(data):
            raise ValueError("truncated GLOB record header")
        record_name, record_size, record_unused, record_flags = RECORD_HEADER.unpack_from(
            data, offset
        )
        offset += RECORD_HEADER.size
        record_end = offset + record_size
        if (
            record_unused != 0
            or record_flags != 0
            or record_end > len(data)
        ):
            raise ValueError("invalid diagnostic record header")
        if record_name == b"GLOB":
            name_data, offset = parse_subrecord(data, offset, b"NAME")
            type_data, offset = parse_subrecord(data, offset, b"FNAM")
            value_data, offset = parse_subrecord(data, offset, b"FLTV")
            if offset != record_end:
                raise ValueError("unexpected data in GLOB record")
            if not name_data.endswith(b"\0") or len(type_data) != 1 or len(value_data) != 4:
                raise ValueError("invalid GLOB value layout")
            try:
                global_name = name_data[:-1].decode("ascii", "strict")
                global_type = type_data.decode("ascii", "strict")
            except UnicodeDecodeError as error:
                raise ValueError("GLOB metadata is not ASCII") from error
            if not global_name or global_type not in ("s", "l", "f"):
                raise ValueError("invalid GLOB metadata")
            (global_value,) = struct.unpack("<f", value_data)
            globals_found.append((global_name, global_type, global_value))
        elif record_name == b"CLAS":
            name_data, offset = parse_subrecord(data, offset, b"NAME")
            cldt, offset = parse_subrecord(data, offset, b"CLDT")
            if offset != record_end or len(cldt) != 60:
                raise ValueError("invalid CLAS record layout")
            class_id = name_data.rstrip(b"\0").decode("ascii", "strict")
            class_data = struct.unpack("<15i", cldt)
            if class_data[2] not in (0, 1, 2) or class_data[13] not in (0, 1):
                raise ValueError("invalid CLAS data")
        elif record_name == b"RACE":
            name_data, offset = parse_subrecord(data, offset, b"NAME")
            radt, offset = parse_subrecord(data, offset, b"RADT")
            if offset != record_end or len(radt) != 140:
                raise ValueError("invalid RACE record layout")
            race_id = name_data.rstrip(b"\0").decode("ascii", "strict")
            race_data = struct.unpack("<30i4fi", radt)
            if race_data[-1] & ~0x3:
                raise ValueError("invalid RACE flags")
        elif record_name == b"NPC_":
            name_data, offset = parse_subrecord(data, offset, b"NAME")
            _, offset = parse_subrecord(data, offset, b"FNAM")
            race_data, offset = parse_subrecord(data, offset, b"RNAM")
            class_data, offset = parse_subrecord(data, offset, b"CNAM")
            npdt, offset = parse_subrecord(data, offset, b"NPDT")
            flags, offset = parse_subrecord(data, offset, b"FLAG")
            if offset != record_end or len(npdt) != 52 or len(flags) != 4:
                raise ValueError("invalid NPC_ record layout")
            player_id = name_data.rstrip(b"\0").decode("ascii", "strict")
            player_race = race_data.rstrip(b"\0").decode("ascii", "strict")
            player_class = class_data.rstrip(b"\0").decode("ascii", "strict")
            if player_race != DIAGNOSTIC_RACE_ID or player_class != DIAGNOSTIC_CLASS_ID:
                raise ValueError("diagnostic player class/race does not match")
        elif record_name == b"GMST":
            name_data, offset = parse_subrecord(data, offset, b"NAME")
            if offset + SUBRECORD_HEADER.size > record_end:
                raise ValueError("truncated GMST value")
            value_name, _ = SUBRECORD_HEADER.unpack_from(data, offset)
            if value_name not in (b"FLTV", b"INTV"):
                raise ValueError("unsupported diagnostic GMST value type")
            value_data, offset = parse_subrecord(data, offset, value_name)
            if offset != record_end or len(value_data) != 4:
                raise ValueError("invalid GMST record layout")
            setting_name = name_data.rstrip(b"\0").decode("ascii", "strict")
            if value_name == b"FLTV":
                (setting_value,) = struct.unpack("<f", value_data)
                game_settings.append((setting_name, setting_value))
            else:
                (setting_value,) = struct.unpack("<i", value_data)
                integer_game_settings.append((setting_name, setting_value))
        elif record_name == b"SKIL":
            index_data, offset = parse_subrecord(data, offset, b"INDX")
            skill_data, offset = parse_subrecord(data, offset, b"SKDT")
            if offset != record_end or len(index_data) != 4 or len(skill_data) != 24:
                raise ValueError("invalid SKIL record layout")
            (skill_index,) = struct.unpack("<i", index_data)
            attribute, specialization, *_ = struct.unpack("<ii4f", skill_data)
            if not 0 <= skill_index < DIAGNOSTIC_SKILL_COUNT:
                raise ValueError("invalid SKIL index")
            if not 0 <= attribute < 8 or specialization not in (0, 1, 2):
                raise ValueError("invalid SKIL data")
            skill_indices.append(skill_index)
        elif record_name == b"MGEF":
            index_data, offset = parse_subrecord(data, offset, b"INDX")
            effect_data, offset = parse_subrecord(data, offset, b"MEDT")
            if offset != record_end or len(index_data) != 4 or len(effect_data) != 36:
                raise ValueError("invalid MGEF record layout")
            (effect_index,) = struct.unpack("<i", index_data)
            school, base_cost, flags, red, green, blue, size, speed, cap = (
                struct.unpack("<ifiiii3f", effect_data)
            )
            if (
                effect_index not in EMPTY_CELL_MAGIC_EFFECT_INDICES
                or school != 0
                or base_cost != 1.0
                or flags != 0
                or (red, green, blue) != (255, 255, 255)
                or (size, speed, cap) != (1.0, 1.0, 1.0)
            ):
                raise ValueError("diagnostic MGEF data does not match")
            magic_effect_indices.append(effect_index)
        elif record_name == b"STAT":
            if static_id is not None or static_model is not None:
                raise ValueError("more than one diagnostic STAT record")
            name_data, offset = parse_subrecord(data, offset, b"NAME")
            model_data, offset = parse_subrecord(data, offset, b"MODL")
            if offset != record_end:
                raise ValueError("invalid STAT record layout")
            if not name_data.endswith(b"\0") or not model_data.endswith(b"\0"):
                raise ValueError("diagnostic STAT strings are not terminated")
            static_id = name_data[:-1].decode("ascii", "strict")
            static_model = model_data[:-1].decode("ascii", "strict")
        elif record_name == b"CELL":
            if cell_name is not None:
                raise ValueError("more than one diagnostic CELL record")
            name_data, offset = parse_subrecord(data, offset, b"NAME")
            cell_data, offset = parse_subrecord(data, offset, b"DATA")
            if len(cell_data) != 12:
                raise ValueError("invalid CELL record layout")
            if not name_data.endswith(b"\0"):
                raise ValueError("diagnostic CELL name is not terminated")
            cell_name = name_data[:-1].decode("ascii", "strict")
            flags, grid_x, grid_y = struct.unpack("<iii", cell_data)
            if flags != 0x01 or grid_x != 0 or grid_y != 0:
                raise ValueError("diagnostic CELL must be an empty interior at grid zero")
            if offset < record_end:
                reference_data, offset = parse_subrecord(data, offset, b"FRMR")
                reference_name, offset = parse_subrecord(data, offset, b"NAME")
                position_data, offset = parse_subrecord(data, offset, b"DATA")
                if (
                    offset != record_end
                    or reference_data != struct.pack("<I", 1)
                    or not reference_name.endswith(b"\0")
                    or len(position_data) != 24
                ):
                    raise ValueError("invalid diagnostic CELL reference layout")
                reference_id = reference_name[:-1].decode("ascii", "strict")
                if reference_id != DIAGNOSTIC_STATIC_ID:
                    raise ValueError("diagnostic CELL reference ID does not match")
                cell_reference_count = 1
                cell_reference_position = struct.unpack("<6f", position_data)
        else:
            raise ValueError(f"unexpected diagnostic record: {record_name!r}")
    if offset != len(data):
        raise ValueError("unexpected trailing data after declared records")
    result = MinimalOmwgame(
        version_bits=version_bits,
        file_type=file_type,
        author=author,
        description=description,
        records=records,
        globals=tuple(globals_found),
        class_id=class_id,
        race_id=race_id,
        player_id=player_id,
        game_settings=tuple(game_settings),
        integer_game_settings=tuple(integer_game_settings),
        skill_indices=tuple(skill_indices),
        magic_effect_indices=tuple(magic_effect_indices),
        cell_name=cell_name,
        static_id=static_id,
        static_model=static_model,
        cell_reference_count=cell_reference_count,
        cell_reference_position=cell_reference_position,
    )
    if result.version_bits != ESM_VERSION_130_BITS:
        raise ValueError("minimal master is not ESM 1.30")
    if result.file_type != ESM_MASTER_TYPE:
        raise ValueError("minimal master must be type 1")
    expected_globals = CORE_GLOBALS + (
        EMPTY_CELL_GLOBALS if result.cell_name is not None else ()
    )
    if result.globals != expected_globals:
        raise ValueError("minimal master core globals do not match")
    if result.class_id != DIAGNOSTIC_CLASS_ID or result.race_id != DIAGNOSTIC_RACE_ID:
        raise ValueError("minimal master class/race bootstrap does not match")
    if result.player_id != DIAGNOSTIC_PLAYER_ID:
        raise ValueError("minimal master player bootstrap does not match")
    expected_float_game_settings = DIAGNOSTIC_GMSTS + (
        EMPTY_CELL_FLOAT_GMSTS if result.cell_name is not None else ()
    )
    for (actual_name, actual_value), (expected_name, expected_value) in zip(
        result.game_settings, expected_float_game_settings, strict=True
    ):
        if actual_name != expected_name or not abs(actual_value - expected_value) < 1e-6:
            raise ValueError("minimal master game setting bootstrap does not match")
    expected_integer_game_settings = (
        EMPTY_CELL_INTEGER_GMSTS if result.cell_name is not None else ()
    )
    if result.integer_game_settings != expected_integer_game_settings:
        raise ValueError("minimal master integer game setting bootstrap does not match")
    if result.skill_indices != tuple(range(DIAGNOSTIC_SKILL_COUNT)):
        raise ValueError("minimal master skill bootstrap does not match")
    expected_magic_effects = (
        EMPTY_CELL_MAGIC_EFFECT_INDICES if result.cell_name is not None else ()
    )
    if result.magic_effect_indices != expected_magic_effects:
        raise ValueError("minimal master magic-effect bootstrap does not match")
    if result.cell_name not in (None, DIAGNOSTIC_CELL_NAME):
        raise ValueError("minimal master diagnostic cell does not match")
    if result.static_id is None and result.static_model is None:
        if result.cell_reference_count != 0 or result.cell_reference_position is not None:
            raise ValueError("diagnostic CELL reference has no STAT record")
    elif (
        result.static_id != DIAGNOSTIC_STATIC_ID
        or result.static_model != DIAGNOSTIC_STATIC_MODEL
        or result.cell_reference_count != 1
        or result.cell_reference_position != DIAGNOSTIC_REFERENCE_POSITION
    ):
        raise ValueError("minimal master diagnostic geometry does not match")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--author", default="OpenMW PS3")
    parser.add_argument(
        "--description",
        default="Legal engine-entry diagnostic; no Bethesda content.",
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if args.output.exists() and not args.force:
        parser.error(f"output already exists (use --force): {args.output}")
    data = build_minimal_omwgame(args.author, args.description)
    parsed = parse_minimal_omwgame(data)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(data)
    result = {
        "schema_version": 1,
        "path": str(args.output.resolve()),
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "version_bits": f"0x{parsed.version_bits:08x}",
        "type": parsed.file_type,
        "records": parsed.records,
        "author": parsed.author,
        "description": parsed.description,
    }
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
