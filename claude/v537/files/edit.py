"""The new components/vfs/manager.cpp from the upstream text. Every original line stays: it is what runs with the switch file
USRDIR/config/file-map-original, and for a second manager."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
HEADER = '/mnt/h/OpenMW PS3/claude/v537/files/FileIndex.hpp'


def text(original):
    def once(old, new):
        nonlocal original
        assert original.count(old) == 1, (original.count(old), old)
        original = original.replace(old, new)
    original = original.replace('\r\n', '\n')
    once('#include "recursivedirectoryiterator.hpp"\n', '#include "recursivedirectoryiterator.hpp"\n'
         f'#include "{HEADER}"\n#include <cstdio>\n#include <map>\n#include <mutex>\n#ifdef CLAUDE_FILES_TEST\nextern bool claudeFilesOriginal;\n#endif\n')
    once('''namespace VFS
{
    Manager::Manager() = default;

    Manager::~Manager() = default;
''', '''namespace VFS
{
    // Claude 2026-12-22 (v5.37): the one manager of the game keeps its list in FileIndex.hpp's form; mIndex stays empty.
    namespace
    {
        struct Compact537
        {
            // On the PS3 every address fits into 32 bits.
            using Stored = std::conditional_t<sizeof(void*) == 8 && !Small, std::uintptr_t, std::uint32_t>;
            const Manager* owner = nullptr;
            ClaudeFiles::Index<File, Stored> files;
            // Parts of the list that somebody walks through, as the map that the iterators expect. A script may keep
            // such an iterator for as long as it likes, so a part stays. There are few: folders of animations, l10n, splash.
            std::mutex mutex;
            std::map<std::string, FileMap, std::less<>> parts;
            FileMap none;

            static bool wanted()
            {
#ifdef CLAUDE_FILES_TEST
                return !claudeFilesOriginal;
#else
                std::FILE* const marker = std::fopen("/dev_hdd0/game/OMWP00010/USRDIR/config/file-map-original", "rb");
                if (marker != nullptr)
                    std::fclose(marker);
                return marker == nullptr;
#endif
            }
            void build(const FileMap& index)
            {
                std::size_t text = 0, count = 0;
                std::string_view before;
                for (const auto& [path, file] : index)
                {
                    text += files.room(path.view(), count++ % files.Run ? before : std::string_view());
                    before = path.view();
                }
                files.clear();
                files.reserve(count, text);
                for (const auto& [path, file] : index)
                    files.add(path.view(), file);
                files.finish();
            }
            void forget()
            {
                owner = nullptr;
                files.clear();
                parts.clear();
            }
            // The paths from the first that is not less than `from` up to the first that is not less than `to`.
            RecursiveDirectoryRange range(const std::string& from, const std::string& to)
            {
                const std::size_t first = files.lower(from), last = files.lower(to);
                if (first >= last)
                    return { none.cbegin(), none.cend() };
                return part(from, first, last);
            }
            RecursiveDirectoryRange part(const std::string& name, std::size_t first, std::size_t last)
            {
                const std::lock_guard<std::mutex> lock(mutex);
                const auto [found, isNew] = parts.try_emplace(name);
                FileMap& map = found->second;
                if (isNew)
                    files.walk(first, last,
                        [&](const std::string& path, File* file) { map.emplace_hint(map.end(), Path::Normalized(path), file); });
                return { map.cbegin(), map.cend() };
            }
        };
        Compact537 compact537;
    }

    Manager::Manager() = default;

    Manager::~Manager()
    {
        if (compact537.owner == this)
            compact537.forget();
    }
''')
    original = original.replace('sizeof(void*) == 8 && !Small', 'CLAUDE_FILES_WIDE')
    once('''    {
        mIndex.clear();
        mArchives.clear();
''', '''    {
        if (compact537.owner == this)
            compact537.forget();
        mIndex.clear();
        mArchives.clear();
''')
    once('''            archive->listResources(mIndex);
''', '''            archive->listResources(mIndex);

        if ((compact537.owner == nullptr || compact537.owner == this) && Compact537::wanted())
        {
            compact537.parts.clear();
            compact537.build(mIndex);
            compact537.owner = this;
            mIndex.clear();
        }
''')
    for kind in ('const Path::Normalized& name', 'Path::NormalizedView name'):
        view = 'name.view()' if '&' in kind else 'name.value()'
        once(f'''    bool Manager::exists({kind}) const
    {{
''', f'''    bool Manager::exists({kind}) const
    {{
        if (compact537.owner == this)
            return compact537.files.find({view}) != nullptr;
''')
    for start, call in (('std::filesystem::file_time_type Manager::getLastModified', 'getLastModified'), ('std::string Manager::getStem', 'getStem')):
        once(f'''    {start}(VFS::Path::NormalizedView name) const
    {{
''', f'''    {start}(VFS::Path::NormalizedView name) const
    {{
        if (compact537.owner == this)
        {{
            const File* file = compact537.files.find(name.value());
            if (file == nullptr)
                throw std::runtime_error("Resource '" + std::string(name.value()) + "' not found");
            return file->{call}();
        }}
''')
    once('''    RecursiveDirectoryRange Manager::getRecursiveDirectoryIterator(std::string_view path) const
    {
        if (path.empty())
            return { mIndex.begin(), mIndex.end() };
        std::string normalized = Path::normalizeFilename(path);
''', '''    RecursiveDirectoryRange Manager::getRecursiveDirectoryIterator(std::string_view path) const
    {
        if (path.empty())
            return getRecursiveDirectoryIterator();
        std::string normalized = Path::normalizeFilename(path);
        if (compact537.owner == this)
        {
            if (normalized.empty())   // "/": the lines below find nothing between the first path and itself
                return { compact537.none.cbegin(), compact537.none.cend() };
            std::string next = normalized;
            ++next.back();
            return compact537.range(normalized, next);
        }
''')
    once('''        if (path.value().empty())
            return { mIndex.begin(), mIndex.end() };
''', '''        if (path.value().empty())
            return getRecursiveDirectoryIterator();
        if (compact537.owner == this)
        {
            const std::string from(path.value());
            std::string next = from;
            ++next.back();
            return compact537.range(from, next);
        }
''')
    once('''    RecursiveDirectoryRange Manager::getRecursiveDirectoryIterator() const
    {
''', '''    RecursiveDirectoryRange Manager::getRecursiveDirectoryIterator() const
    {
        if (compact537.owner == this)
            return compact537.part({}, 0, compact537.files.size());
''')
    once('''        assert(Path::isNormalized(normalizedPath));
        const auto it = mIndex.find(normalizedPath);
''', '''        assert(Path::isNormalized(normalizedPath));
        if (compact537.owner == this)
        {
            File* const file = compact537.files.find(normalizedPath);
            return file == nullptr ? nullptr : file->open();
        }
        const auto it = mIndex.find(normalizedPath);
''')
    once('#include <map>\n', '#include <map>\n#include <type_traits>\n#ifdef CLAUDE_FILES_TEST\n#define CLAUDE_FILES_WIDE true\n#else\n#define CLAUDE_FILES_WIDE false\n#endif\n')
    return original
