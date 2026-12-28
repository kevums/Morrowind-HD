# WP-010 PPU C++20 capability report

- Compiler: `ppu-g++ (GCC) 13.2.0`
- ELF: `/mnt/f/DEV/OpenMW PS3/openmw-ps3/build/wp010-probe/platform/ps3/probe/openmw_ps3_cxx20_probe.elf`
- ELF SHA-256: `948ba63fb6634fafb4a97475b8097725e214db8cc26cf01e458628554a4c9de0`
- Runtime evidence: `emulator_tested`
- Emulator: `RPCS3 v0.0.42-19745-2dc6cf01 Alpha | master`

| Capability | Status | Result | Detail |
|---|---|---:|---|
| `cxx20_language_mode` | `emulator_tested` | PASS | __cplusplus=202002,__cpp_exceptions=199711,__cpp_rtti=199711 |
| `exceptions` | `emulator_tested` | PASS | throw/catch and stack unwinding returned normally |
| `rtti_dynamic_cast` | `emulator_tested` | PASS | type=N12_GLOBAL__N_118PolymorphicDerivedE |
| `static_initialization` | `emulator_tested` | PASS | global constructor ran before main |
| `static_destruction` | `emulator_tested` | PASS | global destructor reached |
| `threads_mutex_condition_tls` | `emulator_tested` | PASS | std::thread,mutex,recursive_mutex,condition_variable,thread_local |
| `atomics` | `emulator_tested` | PASS | u32_always_lock_free=1,u64_always_lock_free=1,u32_runtime_lock_free=1,u64_runtime_lock_free=1 |
| `chrono_and_sleep` | `emulator_tested` | PASS | steady=1,requested_us=20000,observed_us=20148 |
| `filesystem` | `emulator_tested` | PASS | size=8,entries=1,renamed=1 |
| `cxx20_library_types` | `emulator_tested` | PASS | span=1,optional=1,variant=1,type_traits=1,sizeof_pointer=8 |
| `aligned_allocation` | `emulator_tested` | PASS | 16:1 64:1 128:1 256:1  |
| `endian` | `emulator_tested` | PASS | std::endian::big |
| `large_file_offsets` | `emulator_tested` | PASS | sizeof(off_t)=8,max=9223372036854775807 |
| `floating_point_environment` | `emulator_tested` | PASS | iec559=1,has_denorm=1,subnormal_arithmetic=1,round_style=1,fpscr_raw=0x4000,method=PowerPC_mffs,c_fenv_api=unavailable_in_bundled_newlib |
| `locale_utf` | `emulator_tested` | PASS | classic=C,environment_locale=1,utf8_bytes=13 |
| `udp_socket` | `emulator_tested` | PASS | netInitialize=0,socket=1073741848,loopback_bytes_sent=16 |
| `process_memory_usage` | `emulator_tested` | PASS | initial_sbrk=0x40001000,current_sbrk=0x40009000,heap_delta_bytes=32768,method=sbrk_samples_plus_linker_map_and_ppu_size |

Compile-only results prove only that the complete probe compiled and linked. RPCS3 and physical-console evidence are promoted only from attached logs.
