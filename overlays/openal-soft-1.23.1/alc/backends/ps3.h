#ifndef ALC_BACKENDS_PS3_H
#define ALC_BACKENDS_PS3_H

#include "base.h"

struct Ps3BackendFactory final : public BackendFactory
{
    bool init() override;
    bool querySupport(BackendType type) override;
    std::string probe(BackendType type) override;
    BackendPtr createBackend(DeviceBase* device, BackendType type) override;

    static BackendFactory& getFactory();
};

#endif
