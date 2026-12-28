find_package(Python3 REQUIRED COMPONENTS Interpreter)

add_test(NAME goty_osg_asset_audit
    COMMAND "${Python3_EXECUTABLE}"
        "${CMAKE_SOURCE_DIR}/tools/test_audit_goty_osg_assets.py")
set_property(TEST goty_osg_asset_audit PROPERTY LABELS "WP-430;assets")
