# WP1431: persistent exterior loading

WP1430 v2.61 is rejected by the owner: entering a building and leaving still
removes exterior scenery. The owner explicitly requests RPCS3 testing again,
including repeated area changes and loading speed. This supersedes the earlier
request to stop emulator work. A successful save reload is insufficient.

The new hardware trace is preserved at
`reports/hardware/wp1431-exterior-blocked-20260926/openmw_ps3_w1430_exterior_transition.txt`.
Its SHA-256 is `e4c380f01b6f147437115c3c2da74a0f1e5540cddce5038a2e1900817fe0cc5a`.
Generation 1 reaches 153 residents. During movement its kernel-only admission
check blocks while residents are retired. Generation 2 returns outside with
7,708,672 kernel-free bytes; reclamation increases this to 7,839,744, below
the 8,388,608 near admission threshold. No new reference activates: 172 remain
pending with only eight resident references. Later samples show six resident
references and 174 pending, still blocked. Allocator free space increases from
5,351,168 to 6,771,264 bytes but the kernel-only check cannot use that information.
Total allocator free bytes do not establish a contiguous allocation guarantee.

The first emulator observation uses the exact WP1430 delivery executable, its
unchanged payload, an isolated writable copy of the owner save and ordinary
controller input. No console teleport or startup shortcut substitutes for doors.
Runtime: `reports/runtime/wp1431-transition-reproduction-0001`.
The inherited session checks validate executable identity, content, restoration
and ordinary Load only; door and streaming acceptance require separate evidence.

The baseline reproduction completed with all fixture/restoration checks passing.
Capture 21 shows the Census and Excise Office interior; capture 22 identifies
the actual exit to Seyda Neen; capture 23 shows bare terrain after leaving.
Closed TTY records the interior unloading and all nine exterior cells loading.
The closed exterior trace then records generation 2 blocked at seven residents,
165 pending, 5,742,592 kernel-free bytes and 11,115,424 allocator-free bytes.
This reproduces the owner's symptom despite a different memory balance.

The WP1431 first candidate retains a real 2 MiB malloc block during near-object
insertion batches and permits a 6 MiB kernel minimum only while it is held.
Allocation must use the existing arena without reducing kernel-free memory;
far-object admission remains unchanged. Host sanitizer tests and native
one-unit reconstruction/isolation checks pass. Its executable SHA-256 is
`641c9edf17a91f87c31fea8d79e541b126038bfdac651b0ffb535c19776ba486`.
The baseline emulator's final kernel reading is below this candidate's 6 MiB
minimum, so its effectiveness remains uncertain and must be tested directly.
Work is in progress. No WP1431 package or hardware acceptance is claimed here.

The WP1431 candidate test is now closed and rejected: captures 17 and 20 show
the actual interior and exit, while captures 21 and 22 show the empty exterior.
Generation 2 reaches only seven residents, with 164 pending objects, 7,446,528
kernel-free bytes and 9,836,912 allocator-free bytes. No fallback admission
succeeds. This does not distinguish failed contiguous allocation from rejected
heap growth; WP1432 tests smaller real blocks and adds rejection reasons.
