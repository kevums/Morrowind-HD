#include <chrono>
#include <condition_variable>
#include <mutex>
#include <thread>
#include <type_traits>

static_assert(std::is_copy_constructible<std::thread::id>::value,
    "the Cell gthread handle must support C++11 thread IDs");

int openmwPs3CompileGthreadCxx11Surface()
{
    std::mutex mutex;
    std::condition_variable condition;
    std::unique_lock<std::mutex> lock(mutex);
    const std::cv_status status
        = condition.wait_for(lock, std::chrono::milliseconds(0));
    const bool defaultId = std::this_thread::get_id() == std::thread::id();
    return status == std::cv_status::timeout && defaultId ? 0 : 1;
}
