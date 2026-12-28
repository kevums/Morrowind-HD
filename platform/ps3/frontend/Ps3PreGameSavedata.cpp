#include "Ps3PreGameSavedata.hpp"

#include <array>
#include <cstddef>
#include <cstring>

#include <sys/memory.h>
#include <sysutil/save.h>

namespace OpenMWPS3::Frontend
{
    namespace
    {
        constexpr const char* DirectoryName = "OPENMWPS3-INPUT";
        constexpr const char* FileName = "INPUTCFG";
        constexpr std::uint32_t MemoryContainerBytes = 5U * 1024U * 1024U;

        enum class Operation : std::uint8_t
        {
            Load,
            Save,
        };

        struct CallbackContext
        {
            Operation operation = Operation::Load;
            Input::PreGameSelectionRecord record {};
            sysSaveSystemFileParam parameter {};
            Ps3SavedataStatus status = Ps3SavedataStatus::NativeFailure;
            std::uint32_t transferredBytes = 0;
            bool fileIssued = false;
            bool expectedFileFound = false;
        };

        CallbackContext* ActiveContext = nullptr;

        CallbackContext* context(sysSaveCallbackResult* result)
        {
            if (result != nullptr && result->user_data != nullptr)
                return static_cast<CallbackContext*>(result->user_data);
            return ActiveContext;
        }

        void statusCallback(sysSaveCallbackResult* result,
            sysSaveStatusIn* in, sysSaveStatusOut* out)
        {
            if (result == nullptr || in == nullptr || out == nullptr)
                return;
            std::memset(out, 0, sizeof(*out));
            CallbackContext* const active = context(result);
            if (active == nullptr)
            {
                result->result = SYS_SAVE_CALLBACK_RESULT_ERROR;
                return;
            }

            result->result = SYS_SAVE_CALLBACK_RESULT_CONTINUE;
            if (active->operation == Operation::Load)
            {
                out->setParam = &in->getParam;
                out->recreateMode
                    = SYS_SAVE_RECREATE_MODE_OVERWRITE_NOT_CORRUPTED;
                if (in->isNew != 0)
                {
                    active->status = Ps3SavedataStatus::NotFound;
                    result->result = SYS_SAVE_CALLBACK_RESULT_NOT_FOUND;
                    return;
                }
                for (std::uint32_t index = 0; index < in->numFiles; ++index)
                {
                    const sysSaveFileStatus& file = in->fileList[index];
                    if (file.fileType == SYS_SAVE_FILETYPE_STANDARD_FILE
                        && std::strcmp(file.filename, FileName) == 0)
                    {
                        active->expectedFileFound = true;
                        if (file.fileSize
                            != Input::PreGameSelectionRecordSize)
                        {
                            active->status = Ps3SavedataStatus::Corrupt;
                            result->result
                                = SYS_SAVE_CALLBACK_RESULT_CORRUPTED;
                        }
                        break;
                    }
                }
                if (!active->expectedFileFound)
                {
                    active->status = Ps3SavedataStatus::NotFound;
                    result->result = SYS_SAVE_CALLBACK_RESULT_NOT_FOUND;
                }
                return;
            }

            active->parameter = {};
            std::strncpy(active->parameter.title, "OpenMW PS3",
                sizeof(active->parameter.title) - 1);
            std::strncpy(active->parameter.subtitle,
                "Control profile", sizeof(active->parameter.subtitle) - 1);
            std::strncpy(active->parameter.detail,
                "Pre-game input selection", sizeof(active->parameter.detail) - 1);
            std::strncpy(active->parameter.listParameter, "INPUT",
                sizeof(active->parameter.listParameter) - 1);
            out->setParam = &active->parameter;
            out->recreateMode = SYS_SAVE_RECREATE_MODE_DELETE;
            if (in->freeSpaceKB + in->sizeKB < in->systemSizeKB + 1)
            {
                active->status = Ps3SavedataStatus::MemoryFailure;
                result->result = SYS_SAVE_CALLBACK_RESULT_NO_SPACE_LEFT;
                result->missingSpaceKB
                    = in->systemSizeKB + 1 - in->freeSpaceKB - in->sizeKB;
            }
        }

        void fileCallback(sysSaveCallbackResult* result,
            sysSaveFileIn* in, sysSaveFileOut* out)
        {
            if (result == nullptr || in == nullptr || out == nullptr)
                return;
            std::memset(out, 0, sizeof(*out));
            CallbackContext* const active = context(result);
            if (active == nullptr)
            {
                result->result = SYS_SAVE_CALLBACK_RESULT_ERROR;
                return;
            }

            if (!active->fileIssued)
            {
                out->fileOperation = active->operation == Operation::Load
                    ? SYS_SAVE_FILE_OPERATION_READ
                    : SYS_SAVE_FILE_OPERATION_WRITE;
                out->fileType = SYS_SAVE_FILETYPE_STANDARD_FILE;
                out->filename = const_cast<char*>(FileName);
                out->offset = 0;
                out->size = Input::PreGameSelectionRecordSize;
                out->bufferSize = Input::PreGameSelectionRecordSize;
                out->buffer = active->record.data();
                active->fileIssued = true;
                result->incrementProgress = 100;
                result->result = SYS_SAVE_CALLBACK_RESULT_CONTINUE;
                return;
            }

            active->transferredBytes = in->previousOperationResultSize;
            if (in->previousOperationResultSize
                != Input::PreGameSelectionRecordSize)
            {
                active->status = Ps3SavedataStatus::Corrupt;
                result->result = SYS_SAVE_CALLBACK_RESULT_CORRUPTED;
                return;
            }
            active->status = Ps3SavedataStatus::Ready;
            result->result = SYS_SAVE_CALLBACK_RESULT_DONE;
        }

        Ps3SavedataResult run(Operation operation,
            const Input::PreGameSelectionRecord& input)
        {
            Ps3SavedataResult result;
            if (ActiveContext != nullptr)
            {
                result.status = Ps3SavedataStatus::Busy;
                return result;
            }

            CallbackContext active;
            active.operation = operation;
            active.record = input;
            alignas(16) std::array<std::uint8_t,
                sizeof(sysSaveFileStatus)> callbackBuffer {};
            sysSaveBufferSettings bufferSettings {};
            bufferSettings.maxDirectories = 1;
            bufferSettings.maxFiles = 1;
            bufferSettings.bufferSize = callbackBuffer.size();
            bufferSettings.buffer = callbackBuffer.data();

            sys_mem_container_t container = 0;
            const std::int32_t containerResult
                = sysMemContainerCreate(&container, MemoryContainerBytes);
            if (containerResult != 0)
            {
                result.status = Ps3SavedataStatus::MemoryFailure;
                result.nativeResult = containerResult;
                return result;
            }

            ActiveContext = &active;
            const std::int32_t nativeResult = operation == Operation::Load
                ? sysSaveAutoLoad2(SYS_SAVE_CURRENT_VERSION, DirectoryName,
                    SYS_SAVE_ERROR_DIALOG_NONE, &bufferSettings,
                    statusCallback, fileCallback, container, &active)
                : sysSaveAutoSave2(SYS_SAVE_CURRENT_VERSION, DirectoryName,
                    SYS_SAVE_ERROR_DIALOG_NONE, &bufferSettings,
                    statusCallback, fileCallback, container, &active);
            ActiveContext = nullptr;
            static_cast<void>(sysMemContainerDestroy(container));

            result.status = active.status;
            result.record = active.record;
            result.nativeResult = nativeResult;
            result.transferredBytes = active.transferredBytes;
            if (nativeResult == SYS_SAVE_RETURN_DONE
                && active.status != Ps3SavedataStatus::Ready)
                result.status = Ps3SavedataStatus::NativeFailure;
            else if (nativeResult != SYS_SAVE_RETURN_DONE
                && active.status == Ps3SavedataStatus::NativeFailure)
                result.status = Ps3SavedataStatus::NativeFailure;
            return result;
        }
    }

    Ps3SavedataResult Ps3PreGameSavedata::load()
    {
        return run(Operation::Load, {});
    }

    Ps3SavedataResult Ps3PreGameSavedata::save(
        const Input::PreGameSelectionRecord& record)
    {
        return run(Operation::Save, record);
    }
}
