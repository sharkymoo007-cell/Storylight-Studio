import * as THREE from './build/three.module.min.js'
import { OrbitControls } from './examples/jsm/controls/OrbitControls.js'
import { GLTFLoader } from './examples/jsm/loaders/GLTFLoader.js'
const $=id=>document.getElementById(id)
const q=new URLSearchParams(location.search)
const registered=/^[1-9][0-9]*$/.test(q.get('registered')||'')?q.get('registered'):null
const id=registered?'registered-asset':q.get('asset')||''
const isScene=false
const isWorld=false
const isSolo=!isWorld&&!isScene
const v=(...a)=>new THREE.Vector3(...a)
async function main(){
 const catalog=await fetch('catalog.json').then(r=>r.json())
 const info=registered?{name:q.get('name')||'GLB model',custom:true}:/^[a-z][a-z0-9_-]{0,55}$/.test(id)&&catalog.find(a=>a.id===id)
 if(!info)throw Error('Asset not found')
 $('label').textContent=isScene?'3D scene':info.name
 const world=new THREE.Scene()
 const camera=new THREE.PerspectiveCamera(35,1,.02,180)
 const renderer=new THREE.WebGLRenderer({alpha:true,antialias:true,preserveDrawingBuffer:false})
 renderer.setPixelRatio(Math.min(1.7,window.devicePixelRatio))
 renderer.outputColorSpace=THREE.SRGBColorSpace
 renderer.toneMapping=THREE.ACESFilmicToneMapping
 renderer.toneMappingExposure=1.04
 $('stage').appendChild(renderer.domElement)
 const ctl=new OrbitControls(camera,renderer.domElement)
 ctl.minDistance=.35;ctl.maxDistance=isSolo?14:72;ctl.maxPolarAngle=Math.PI*.555
 ctl.autoRotateSpeed=1.7
 let [target,radius]=isSolo?(id==='lantern'?[v(0,.41,0),1.96]:[v(0,1.15,0),5.56]):isWorld?[v(0,1,-3),16]:[v(0,1.19,0),8]
 ctl.target.copy(target)
 const hemi=new THREE.HemisphereLight(0xf5f5ff,0x9e776a,1.48)
 world.add(hemi)
 const sun=(c,p,x,y,z)=>{
   let l=new THREE.DirectionalLight(c,p);l.position.set(x,y,z);world.add(l);return l
 }
 sun(0xffdbae,2.1,3,5,2)
 sun(0x87cfff,1.6,-4,3,-4)
 sun(0xffb174,1.54,3,3,-3)
 if(!isSolo){
   world.background=new THREE.Color(0x172747)
   world.fog=new THREE.FogExp2(0x263551,.036)
 }else{
   const g=new THREE.GridHelper(28,56,0x8ba6b4,0x697283)
   g.material.transparent=true;g.material.opacity=.17;g.position.y=-.012;world.add(g)
   const shadow=document.createElement('canvas');shadow.width=shadow.height=128
   const c=shadow.getContext('2d'),grad=c.createRadialGradient(64,64,0,64,64,64)
   grad.addColorStop(0,'#06060aaa');grad.addColorStop(1,'#06060a00');c.fillStyle=grad;c.fillRect(0,0,128,128)
   const plane=new THREE.Mesh(new THREE.PlaneGeometry(1,1),new THREE.MeshBasicMaterial({map:new THREE.CanvasTexture(shadow),transparent:true,depthWrite:false}))
   plane.scale.setScalar(radius*.37);plane.rotation.x=-Math.PI/2;world.add(plane)
 }
 const manager=new THREE.LoadingManager()
 // Only allow the chosen, self-contained GLB and its embedded buffers.
 const assets=[id]
 const sources=assets.map(asset=>registered?'../asset/'+registered:asset+'.glb')
 manager.setURLModifier(path=>{
   if(sources.includes(path)||path.startsWith('blob:')||path.startsWith('data:'))return path
   throw Error('The viewport accepts self-contained models only')
 })
 const meshes=[],mixers=[],roots={},loader=new GLTFLoader(manager)
 await Promise.all(assets.map(async (asset,index)=>{
   const {scene,animations}=await loader.loadAsync(sources[index])
   roots[asset]=scene.children[0]
   world.add(scene)
   scene.traverse(n=>{if(n.isMesh){
     meshes.push(n)
     if(/chestnut|liquorice/i.test(n.material.name))n.material.roughness=.25
   }})
   if(!info.custom&&animations.length){
     const mixer=new THREE.AnimationMixer(scene)
     for(const clip of animations){
       const action=mixer.clipAction(clip);action.setLoop(THREE.LoopOnce,1);action.clampWhenFinished=true;action.play()
     }
     mixers.push(mixer)
   }
 }))
 if(info.custom){
   const box=new THREE.Box3().setFromObject(roots[id].parent)
   const center=box.getCenter(v(0,0,0)),extent=box.getSize(v(0,0,0))
   const largest=Math.max(extent.x,extent.y,extent.z)||1
   const parent=roots[id].parent
   parent.scale.setScalar(2/largest)
   parent.position.copy(center).multiplyScalar(-2/largest)
   parent.position.y+=extent.y/largest
   target=v(0,extent.y/largest,0)
   radius=5.2
 }
 let dirty=true
 $('seek').hidden=$('play').hidden=true
 function spin(on){
   ctl.autoRotate=on;$('spin').setAttribute('aria-pressed',String(on))
   dirty=true
 }
 function setView(name){
   spin(false)
   $('view').value=name
     const dir=({default:isSolo?v(-.49,.18,1):v(.38,.38,1),front:v(0,.12,1),side:v(1,.05,0),back:v(0,.12,-1),top:v(0,1,.001)})[name]
     camera.position.copy(target).addScaledVector(dir.normalize(),radius*Math.max(1,.76/camera.aspect))
     ctl.target.copy(target);camera.fov=35;camera.updateProjectionMatrix();ctl.update()
   dirty=true
 }
 function resize(){
   const w=Math.max(1,$('stage').clientWidth),h=Math.max(1,$('stage').clientHeight)
   renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();dirty=true
 }
 $('spin').onclick=()=>spin(!ctl.autoRotate)
 $('reset').onclick=()=>setView(isScene?'camera':'default')
 $('view').onchange=()=>setView($('view').value)
 $('wire').onclick=()=>{
   const on=$('wire').getAttribute('aria-pressed')!=='true'
   $('wire').setAttribute('aria-pressed',String(on))
   for(const mesh of meshes)mesh.material.wireframe=on
   dirty=true
 }
 $('full').hidden=!document.fullscreenEnabled
 $('full').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen()
 ctl.addEventListener('change',()=>dirty=true)
 ctl.addEventListener('start',()=>spin(false))
 window.addEventListener('resize',resize)
 resize();setView('default')
 $('status').hidden=true
 const draw=now=>{
   if(ctl.autoRotate)ctl.update()
   if(dirty){renderer.render(world,camera);dirty=false}
   requestAnimationFrame(draw)
 }
 draw(performance.now());document.body.dataset.loaded=id
 window.parent.postMessage({type:'storylight-ready',asset:id},location.origin)
}
main().catch(e=>{
 console.error(e)
 $('bar').hidden=$('right').hidden=true
 $('status').textContent='3D preview unavailable. Check WebGL support or open the project in Blender.'
})
