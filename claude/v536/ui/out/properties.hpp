#ifndef OPENMW_LUAUI_PROPERTIES
#define OPENMW_LUAUI_PROPERTIES

#include <MyGUI_Colour.h>
#include <MyGUI_Types.h>
#include <osg/Vec2>
#include <sol/sol.hpp>

#include <components/lua/luastate.hpp>
#include <components/misc/color.hpp>

#include "ps3ui.hpp"

namespace LuaUi
{
    template <typename T>
    constexpr bool isMyGuiIntVector()
    {
        return std::is_same<T, MyGUI::IntPoint>() || std::is_same<T, MyGUI::IntSize>();
    }

    template <typename T>
    constexpr bool isMyGuiVector()
    {
        return isMyGuiIntVector<T>() || std::is_same<T, MyGUI::FloatPoint>() || std::is_same<T, MyGUI::FloatSize>();
    }

    template <typename T>
    constexpr bool isMyGuiColor()
    {
        return std::is_same<T, MyGUI::Colour>();
    }

    template <typename T, typename LuaT>
    T ps3Convert(const LuaT& luaT)
    {
        if constexpr (isMyGuiIntVector<T>())
            return T(static_cast<int>(luaT.x()), static_cast<int>(luaT.y()));
        else if constexpr (isMyGuiVector<T>())
            return T(luaT.x(), luaT.y());
        else if constexpr (isMyGuiColor<T>())
            return T(luaT.r(), luaT.g(), luaT.b(), luaT.a());
        else
            return luaT;
    }

    // As upstream.
    template <typename T, typename LuaT, class Reference>
    sol::optional<T> ps3UpstreamValue(const Reference& reference, std::string_view field, std::string_view errorPrefix)
    {
        const sol::object table(reference);
        sol::object opt = LuaUtil::getFieldOrNil(table, field);
        if (opt != sol::nil && !opt.is<LuaT>())
        {
            std::string error(errorPrefix);
            error += " \"";
            error += field;
            error += "\" has an invalid value \"";
            error += LuaUtil::toString(opt);
            error += "\"";
            throw std::logic_error(error);
        }
        if (!opt.is<LuaT>())
            return sol::nullopt;

        return ps3Convert<T, LuaT>(opt.as<LuaT>());
    }

    // The same without registry references (ps3ui.hpp). Whatever is unusual, a value of a wrong type included, goes to
    // the upstream code. The additional parameters of the functions below only give them other names than those which
    // objects compiled with the upstream header carry along; the linker keeps one body for each name.
    template <typename T, typename LuaT, class Reference>
    sol::optional<T> ps3Value(const Reference& table, std::string_view field, std::string_view errorPrefix)
    {
        if (ps3UiMode() == Ps3UiMode::Original)
            return ps3UpstreamValue<T, LuaT>(table, field, errorPrefix);

        sol::optional<T> value;
        lua_State* const lua = table.lua_state();
        const Ps3Field found = ps3PushField(lua, table.registry_index(), field);
        if (found == Ps3Field::Unusual)
            return ps3UpstreamValue<T, LuaT>(table, field, errorPrefix);
        if (found == Ps3Field::Found)
        {
            const bool valid = sol::stack::check<LuaT>(lua, -1, &sol::no_panic);
            if (valid)
                value = ps3Convert<T, LuaT>(sol::stack::get<LuaT>(lua, -1));
            lua_pop(lua, 2);
            if (!valid)
                return ps3UpstreamValue<T, LuaT>(table, field, errorPrefix);
        }
        if (ps3UiMode() == Ps3UiMode::Verify)
        {
            const sol::optional<T> upstream = ps3UpstreamValue<T, LuaT>(table, field, errorPrefix);
            ps3UiChecked(upstream.has_value() == value.has_value() && (!value.has_value() || *upstream == *value),
                "property", field);
            return upstream;
        }
        return value;
    }

    template <typename T, int Version = 536, class Reference>
    sol::optional<T> parseValue(const Reference& table, std::string_view field, std::string_view errorPrefix)
    {
        if constexpr (isMyGuiVector<T>())
            return ps3Value<T, osg::Vec2f>(table, field, errorPrefix);
        else if constexpr (isMyGuiColor<T>())
            return ps3Value<T, Misc::Color>(table, field, errorPrefix);
        else
            return ps3Value<T, T>(table, field, errorPrefix);
    }

    template <typename T, int Version = 536, class Reference>
    T parseProperty(
        const Reference& props, const Reference& templateProps, std::string_view field, const T& defaultValue)
    {
        auto propOptional = parseValue<T>(props, field, "Property");
        auto templateOptional = parseValue<T>(templateProps, field, "Template property");

        if (propOptional.has_value())
            return propOptional.value();
        else if (templateOptional.has_value())
            return templateOptional.value();
        else
            return defaultValue;
    }

    template <typename T, int Version = 536, class Reference>
    T parseExternal(const Reference& external, std::string_view field, const T& defaultValue)
    {
        auto optional = parseValue<T>(external, field, "External value");

        return optional.value_or(defaultValue);
    }
}

#endif // !OPENMW_LUAUI_PROPERTIES
