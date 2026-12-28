// Exact InterpreterContext::messageBox body, with synthetic engine boundaries.
#include <iostream>
#include <map>
#include <string>
#include <string_view>
#include <vector>
#include "apps/openmw/mwinput/actions.hpp"
#include "components/misc/notnullptr.hpp"

namespace ESM
{
    struct RefId
    {
        std::string value;
        static RefId stringRefId(std::string_view v) { return {std::string(v)}; }
        bool operator==(const RefId&) const = default;
    };
}
struct Ref;
struct RefClass { ESM::RefId getScript(const Ref&) const; };
struct Ref
{
    bool empty = false;
    std::string script;
    bool isEmpty() const { return empty; }
    RefClass getClass() const { return {}; }
};
ESM::RefId RefClass::getScript(const Ref& ref) const { return {ref.script}; }
struct Input
{
    bool pad = true;
    std::map<int,std::string> bindings{{MWInput::A_Inventory,"Circle"},
        {MWInput::A_LookLeftRight,"Right Stick X"},{MWInput::A_LookUpDown,"Right Stick Y"}};
    bool joystickLastUsed() const { return pad; }
    std::string getActionControllerBindingName(int action) const { return bindings.at(action); }
};
struct Windows
{
    std::string text;
    std::vector<std::string> buttons;
    unsigned calls = 0;
    void messageBox(std::string_view value) { ++calls; text=value; buttons.clear(); }
    void interactiveMessageBox(std::string_view value,const std::vector<std::string>& options)
    { ++calls; text=value; buttons=options; }
};
namespace MWBase
{
    using InputManager = ::Input;
    struct Environment
    {
        Input* input = nullptr;
        Windows windows;
        static Environment& get() { static Environment e; return e; }
        Misc::NotNullPtr<InputManager> getInputManager() { return input; }
        Windows* getWindowManager() { return &windows; }
    };
}
namespace MWScript
{
    struct InterpreterContext
    {
        Ref mReference;
        std::map<std::string,std::string> movement{{"#{sForward}","Left Stick Up"},
            {"#{sBack}","Left Stick Down"},{"#{sLeft}","Left Stick Left"},{"#{sRight}","Left Stick Right"}};
        std::string getActionBinding(std::string_view name) const { return movement.at(std::string(name)); }
        void messageBox(std::string_view,const std::vector<std::string>&);
    };
#include WP1386_BODY
}

int main()
{
    using Context=MWScript::InterpreterContext;
    const std::string move="Left Stick Up and Left Stick Down move forward and back. "
        "Left Stick Left and Left Stick Right move side to side";
    const std::string walk=move+", and the mouse looks around.";
    const std::string menu="Right Clicking allows you to use your menus. When you are done with them, "
        "right click again to close them.";
    const std::string correctedWalk=move+". Look around with Right Stick X / Right Stick Y.";
    const std::string correctedMenu="Press Circle to open your menus. Press Circle again to close them.";
    unsigned failures=0, count=0;
    auto test=[&](const char* name,const char* script,const std::string& original,const std::string& expected,
                  bool pad=true,bool empty=false,std::vector<std::string> buttons={"Ok"},
                  bool remapped=false)
    {
        Input input; input.pad=pad;
        if (remapped)
        {
            input.bindings[MWInput::A_Inventory]="Square";
            input.bindings[MWInput::A_LookLeftRight]="Left Stick X";
            input.bindings[MWInput::A_LookUpDown]="Left Stick Y";
        }
        auto& env=MWBase::Environment::get(); env.input=&input; env.windows={};
        Context context; context.mReference={empty,script};
        context.messageBox(original,buttons);
#if defined(__PSL1GHT__)
        const auto& wanted=expected;
#else
        const auto& wanted=original;
#endif
        bool passed=env.windows.text==wanted && env.windows.buttons==buttons && env.windows.calls==1;
        ++count; failures+=!passed;
        std::cout<<"WP1386_CASE name="<<name<<" passed="<<passed<<'\n';
        if (!passed) std::cout<<"observed="<<env.windows.text<<"\nexpected="<<wanted<<'\n';
    };
    test("walk_pad","CharGenWalkNPC",walk,correctedWalk);
    test("menu_pad","CharGenClassNPC",menu,correctedMenu);
    test("walk_kbm","CharGenWalkNPC",walk,walk,false);
    test("menu_kbm","CharGenClassNPC",menu,menu,false);
    test("unrelated_script","AnotherScript",menu,menu);
    test("modded_walk","CharGenWalkNPC",walk+" Follow me.",walk+" Follow me.");
    test("modded_menu","CharGenClassNPC","Use your custom menus.","Use your custom menus.");
    test("translated_menu","CharGenClassNPC","Ouvrez les menus.","Ouvrez les menus.");
    test("null_reference","CharGenWalkNPC",walk,walk,true,true);
    test("wrong_tutorial","CharGenClassNPC",walk,walk);
    test("noninteractive","CharGenClassNPC",menu,menu,true,false,{});
    test("multiple_choices","CharGenClassNPC",menu,menu,true,false,{"Yes","No"});
    test("walk_remapped","CharGenWalkNPC",walk,move+". Look around with Left Stick X / Left Stick Y.",
         true,false,{"Ok"},true);
    test("menu_remapped","CharGenClassNPC",menu,"Press Square to open your menus. Press Square again to close them.",
         true,false,{"Ok"},true);
    std::cout<<"WP1386_DONE cases="<<count<<" failures="<<failures<<'\n';
    return failures ? 1 : 0;
}
