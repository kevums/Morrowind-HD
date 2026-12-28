"""Share of main-thread time per named group of work, per fixture phase.

    share.py <recording> <link> [phase,phase...]      (one column per phase)
"""
import sys,collections,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import symbols,bisect
rec,link=sys.argv[1:3];want=sys.argv[3].split(',') if len(sys.argv)>3 else None
syms=symbols.load(link);st=[s[0] for s in syms]
G=[ # first match from the innermost frame outward decides the group
 ('flames: emitters',('NifOsg::Emitter::emitParticles','osgParticle::ParticleProcessor::traverse','osgParticle::Emitter::','osgParticle::ModularProgram')),
 ('flames: particle systems',('osgParticle::ParticleSystem::update','osgParticle::ParticleSystemUpdater')),
 ('flames: world matrix',('NifOsg::InverseWorldMatrix::operator',)),
 ('HUD/menu: collect',('MyGUI::LayerManager::renderToTarget',)),
 ('HUD/menu: submit',('OsgMyGuiBridge::submit','MyGUIPlatform::Drawable::drawImplementation')),
 ('HUD/menu: final draw',('flushDeferredStereoUi',)),
 ('HUD/menu: windows and widgets',('MWGui::WindowManager::update','MWGui::HUD::','MyGUI::')),
 ('light lists',('SceneUtil::LightListCallback::pushLightState','SceneUtil::LightManager::update','SceneUtil::LightManager::getLight','SceneUtil::LightManager::prepare','SceneUtil::CollectLightCallback','SceneUtil::LightManagerCullCallback','SceneUtil::LightManager::setUniforms')),
 ('focus ray and tooltip',('MWWorld::World::updateFocusObject',)),
 ('stored scenery replay',('retainedFlush',)),
 ('hands, water, see-through parts',('Extractor::walkFirstPerson',)),
 ('ordinary draws',('Extractor::visitLeaf',)),
 ('rest of drawing',('osgUtil::SceneView::draw',)),
 ('skinning/skeleton in cull',('SceneUtil::RigGeometry::cull','SceneUtil::Skeleton::')),
 ('actor flat cull',('Ps3ActorFlatCull',)),
 ('rest of culling',('osgUtil::SceneView::cull',)),
 ('right eye and frame end',('RsxNativeWorldBackend::endWorldFrame',)),
 ('waiting in present',('SDLUtil::GraphicsWindowSDL2::swapBuffersImplementation',)),
 ('animation and scene update',('osgViewer::Viewer::updateTraversal',)),
 ('Codex NPC code',('OpenMWPS3::Real','PlayStationReal','Ps3Real','FullAccess')),
 ('actors and AI',('MWMechanics::MechanicsManager::update',)),
 ('Lua on the main thread',('MWLua::LuaManager::synchronizedUpdate',)),
 ('Lua hand-off (emulator only)',('MWLua::Worker::allowUpdate',)),
 ('local scripts',('OMW::Engine::executeLocalScripts',)),
 ('physics',('MWWorld::World::updatePhysics',)),
 ('streaming and world',('MWWorld::World::update',)),
 ('sound',('MWSound::SoundManager::',)),
 ('input',('MWInput::InputManager::update',)),
 ('rest',('OMW::Engine::frame',)),
]
names={};cls={}
def frame(n):
    if n not in names:names[n]=next((g for g,keys in G if any(x in n for x in keys)),'')
    return names[n]
def fn(a):
    i=bisect.bisect_right(st,a)-1
    return i if i>=0 and a<syms[i][0]+syms[i][1] else -1
P=collections.defaultdict(collections.Counter);N=collections.Counter();order=[]
cache={}
# precedence: scan groups in the order above over the whole stack, so "flames" wins over "culling"
def group(stack):
    k=tuple(stack)
    if k in cache:return cache[k]
    nm=[syms[i][2] if i>=0 else '' for i in stack];r='no stack'
    for n in nm:                       # innermost known frame decides
        g=frame(n)
        if g:r=g;break
    if r=='ordinary draws' and any('Extractor::walkFirstPerson' in n for n in nm):r='hands, water, see-through parts'
    if r in('animation and scene update','rest of culling','actor flat cull') and any('NifOsg::InverseWorldMatrix::operator' in n for n in nm):r='flames: world matrix'
    if r=='HUD/menu: windows and widgets' and any('MWWorld::World::updateFocusObject' in n for n in nm):r='focus ray and tooltip'
    if r=='HUD/menu: windows and widgets' and any('LayerManager::renderToTarget' in n for n in nm):r='HUD/menu: collect'
    cache[k]=r;return r
for l in open(rec):
    p=l.split()
    if len(p)<4 or p[0][0]=='{' or p[1]!='0':continue
    ph=p[0].split('@')[0]
    if want and ph not in want:continue
    if ph not in N:order.append(ph)
    try:s=[fn(int(p[2],16))]+[fn(int(x,16)) for x in p[4:]]
    except ValueError:continue  # a torn line
    N[ph]+=1;P[ph][group(s)]+=1
print('%-34s'%'% of main-thread time'+''.join('%16s'%o[:15] for o in order));print('%-34s'%'samples'+''.join('%16d'%N[o] for o in order))
for g,_ in G+[('no stack',())]:
    if any(P[o][g]/N[o]>=.002 for o in order):print('%-34s'%g+''.join('%16.1f'%(100*P[o][g]/N[o]) for o in order))
