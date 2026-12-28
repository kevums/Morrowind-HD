#pragma once

namespace OpenMWPS3::GameShell
{
    enum class StartupStage : unsigned char
    {
        MainEntered = 1,
        GameShellBegin = 2,
        PreGameEnter = 3,
        PreGameReturn = 4,
        PreGameReady = 5,
        RendererHandoff = 6,
    };

    enum class HandoffStage : unsigned char
    {
        LegacySinkClearBegin = 1,
        LegacySinkClearComplete = 2,
        BoundaryResetBegin = 3,
        BoundaryResetComplete = 4,
        BoundaryStatsBegin = 5,
        BoundaryStatsComplete = 6,
        NativeRuntimeBegin = 7,
        NativeRuntimeComplete = 8,
        ContextAdoptBegin = 9,
        ContextAdoptComplete = 10,
        FilterConfigureBegin = 11,
        FilterConfigureComplete = 12,
        DeviceInitializeBegin = 13,
        DeviceInitializeComplete = 14,
        SinkInstallBegin = 15,
        SinkInstallComplete = 16,
        NativeMarkerBegin = 17,
        NativeMarkerComplete = 18,
        FrameBindingBegin = 19,
        FrameBindingComplete = 20,
        FrameSurfaceBegin = 21,
        FrameSurfaceComplete = 22,
        FrameMarkerBegin = 23,
        FrameMarkerComplete = 24,
        EntryMarkerBegin = 25,
        EntryMarkerComplete = 26,
        StateResolved = 27,
        CleanupBegin = 28,
        SinkUninstallComplete = 29,
        DeviceShutdownComplete = 30,
        InputClearComplete = 31,
        BeginReturn = 32,
    };

    enum class EngineStage : unsigned char
    {
        HandoffReturned = 1,
        WrapBegin = 2,
        ApplicationEntered = 3,
        PlatformInitComplete = 4,
        OsgNotifyComplete = 5,
        ConfigurationManagerComplete = 6,
        EngineConstructComplete = 7,
        RecastConfigureComplete = 8,
        ParseOptionsBegin = 9,
        ParseOptionsComplete = 10,
        PluginCheckBegin = 11,
        PluginCheckComplete = 12,
        EngineGoBegin = 13,
        EngineGoComplete = 14,
        ApplicationReturn = 15,
        WrapReturn = 16,
    };

    enum class EngineConstructorStage : unsigned char
    {
        AllocationBegin = 1,
        FirstMemberBegin = 2,
        EnvironmentComplete = 3,
        DepthOperationBegin = 4,
        DepthOperationComplete = 5,
        ColorOperationComplete = 6,
        BodyEntered = 7,
        HintsComplete = 8,
        FlagsReady = 9,
        WasInitComplete = 10,
        MainReadyComplete = 11,
        SdlInitBegin = 12,
        SdlInitReturn = 13,
        ConstructorComplete = 14,
        AllocationComplete = 15,
        AllocationException = 16,
    };

    enum class SdlInitializationStage : unsigned char
    {
        InitializationBegin = 1,
        VideoBegin = 2,
        VideoReturn = 3,
        JoystickBegin = 4,
        JoystickReturn = 5,
        GameControllerBegin = 6,
        GameControllerReturn = 7,
        SensorBegin = 8,
        SensorReturn = 9,
        InitializationComplete = 10,
        InitializationFailure = 11,
    };

    enum class ParseOptionsStage : unsigned char
    {
        Begin = 1,
        DescriptionComplete = 2,
        ArgumentsComplete = 3,
        NotifyComplete = 4,
        CurrentPathBegin = 5,
        CurrentPathComplete = 6,
        ProcessPathsBegin = 7,
        ProcessPathsComplete = 8,
        ReadConfigurationBegin = 9,
        ReadConfigurationComplete = 10,
        LoggingBegin = 11,
        LoggingComplete = 12,
        SettingsBegin = 13,
        SettingsComplete = 14,
        DebugRecordingComplete = 15,
        MouseComplete = 16,
        EncodingBegin = 17,
        EncodingComplete = 18,
        DataPathsBegin = 19,
        DataPathsComplete = 20,
        ResourceComplete = 21,
        ArchivesComplete = 22,
        ContentComplete = 23,
        GroundcoverComplete = 24,
        StartupComplete = 25,
        ScriptsComplete = 26,
        FallbackBegin = 27,
        FallbackComplete = 28,
        OtherComplete = 29,
        Complete = 30,
    };

    enum class DefaultsSettingsStage : unsigned char
    {
        Begin = 1,
        PathReady = 2,
        MetadataExists = 3,
        NativeOpenComplete = 4,
        NativeBytes = 5,
        ParserBegin = 6,
        ParserComplete = 7,
        StaticDefaultsComplete = 8,
        UserSettingsComplete = 9,
        StaticValuesComplete = 10,
        Complete = 11,
        DefaultsMapCopyBegin = 12,
        DefaultsMapCopyComplete = 13,
        AdditionalDefaultsComplete = 14,
        StaticIndexAllocateBegin = 15,
        StaticIndexAllocateComplete = 16,
        DefaultValuesAllocateBegin = 17,
        DefaultValuesAllocateComplete = 18,
        DefaultValuesCategoryBegin = 19,
        ParserCFileOpenBegin = 20,
        ParserCFileOpenComplete = 21,
        ParserCFileBytes = 22,
        ParserMemoryStreamReady = 23,
    };

    [[nodiscard]] bool recordStartupStage(StartupStage stage);
    [[nodiscard]] bool recordHandoffStage(
        HandoffStage stage, unsigned int value);
    [[nodiscard]] bool recordEngineStage(
        EngineStage stage, unsigned int value);
    [[nodiscard]] bool recordEngineConstructorStage(
        EngineConstructorStage stage, unsigned int value);
    [[nodiscard]] bool recordSdlInitializationStage(
        SdlInitializationStage stage, unsigned int value);
    [[nodiscard]] unsigned int parseOptionsBatchVariant();
    [[nodiscard]] bool recordParseOptionsStage(
        ParseOptionsStage stage, unsigned int value);
    [[nodiscard]] bool runtimeFileReadable(
        const char* path, unsigned int& bytes);
    [[nodiscard]] bool recordDefaultsSettingsStage(
        DefaultsSettingsStage stage, unsigned int value);
    [[nodiscard]] bool recordFatalException(const char* message);
    [[nodiscard]] bool begin();
    void end(int result);
}
