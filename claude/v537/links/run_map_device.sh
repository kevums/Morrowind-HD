# First only the device unit that keeps the small map's surface (claude/v537/map/build_device.py).
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
python3 -B claude/v537/map/build_device.py splitscreen-device-537-map-a > $L/build-map-device.log 2>&1; a=$?
tail -n 3 $L/build-map-device.log | cut -c1-300; echo "device rc=$a"; [ $a = 0 ] || exit $a
python3 -B claude/v536/build/load_kinds.py openmw-ps3/artifacts/diagnostics/splitscreen-device-526-shift1/RsxRenderDevice.cpp.obj openmw-ps3/artifacts/diagnostics/splitscreen-device-537-map-a/RsxRenderDevice.cpp.obj > $L/load-kinds-device.log 2>&1; echo "load kinds rc=$?"; tail -n 4 $L/load-kinds-device.log | cut -c1-300
