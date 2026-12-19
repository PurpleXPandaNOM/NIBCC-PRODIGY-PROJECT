let forest = null

function createForest(canvas, theme, still) {
  const V = THREE.Vector3
  const renderer = new THREE.WebGLRenderer({canvas, antialias:true})
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.6))
  const scene = new THREE.Scene()
  const camera = new THREE.PerspectiveCamera(43, 1, .05, 150)
  const night = theme === 'Night'
  const skyColor = {Night:0x263860, Evening:0xffc699, Morning:0xffe5b0, Daytime:0x98ddfa}[theme]
  scene.background = new THREE.Color(skyColor)
  scene.fog = new THREE.FogExp2(skyColor, .032)
  scene.add(new THREE.HemisphereLight(night?0xabbfff:0xfff7df, 0x56724c, night?1.55:1.85))
  const sun = new THREE.DirectionalLight(night?0xb5cdff:0xffefd2, night?2.1:2.2)
  sun.position.set(-6,9,4)
  scene.add(sun)
  const fill=new THREE.DirectionalLight(0xffdf9d,night?1.1:.65)
  fill.position.set(4,3,7)
  scene.add(fill)
  let seed = 183
  function random(){
    seed = seed*16807%2147483647
    return seed/2147483647
  }
  const geometries = {
    crown:new THREE.DodecahedronGeometry(1,0),
    rock:new THREE.IcosahedronGeometry(1,0),
    limb:new THREE.CylinderGeometry(.7,1,1,8),
    pine:new THREE.ConeGeometry(1,1,8),
    patch:new THREE.CylinderGeometry(1,1,1,24)
  }
  const materials = new Map()
  const up = new V(0,1,0)
  const targets = []
  function shape(type,color,pos,x,y=x,z=x,node=null){
    if(!materials.has(color))materials.set(color,new THREE.MeshStandardMaterial({color,flatShading:true}))
    const mesh = new THREE.Mesh(geometries[type],materials.get(color))
    mesh.position.copy(pos)
    mesh.scale.set(x,y,z)
    scene.add(mesh)
    if(node){
      mesh.userData.node=node
      targets.push(mesh)
    }
    return mesh
  }
  function limb(a,b,radius,node){
    const dir=b.clone().sub(a)
    const wood=shape('limb',0x844927,a.clone().lerp(b,.5),radius,dir.length()+radius*.4,radius,node)
    wood.quaternion.setFromUnitVectors(up,dir.normalize())
  }
  const subjects=subjs()
  const width=Math.max(16,subjects.length*6)
  shape('patch',0x83ad4d,new V(0,-.4,0),width+34,.8,width+34)
  for(let i=0;i<90;i++){
    const a=random()*Math.PI*2
    const d=width*.56+random()*14
    const x=Math.sin(a)*d,z=Math.cos(a)*d
    if(z>0 && Math.abs(x)<width*.53)continue
    const h=2+random()*5
    shape('limb',0x744534,new V(x,h*.22,z),.25,h*.44,.25)
    for(let j=0;j<3;j++)shape('pine',[0x215f49,0x368358,0x549952][j],new V(x,h*(.44+j*.19),z),h*(.32-j*.05),h*.65,h*(.32-j*.05))
  }
  for(let i=0;i<24;i++){
    shape('pine',0x749795,new V((random()-.5)*80,2,-25-random()*11),9,9+random()*18,10)
  }
  for(let i=0;i<38;i++){
    const z=i*.46-8
    shape('patch',0xe3bc78,new V(1.5*Math.sin(z*.62),.012,z),1.1,.02,.52)
  }
  for(let i=0;i<185;i++){
    const x=(random()-.5)*width*1.6,z=random()*15-7
    if(Math.abs(x-1.5*Math.sin(z*.62))<1.25)continue
    const r=.05+random()**5*.38
    shape('rock',[0x629735,0x477e44,0xd7da56,0xfeab54,0x9ba38b][i%5],new V(x,.04,z),r,r*.92,r)
  }
  const roots=[]
  function node(name,pos,parent=null,id=null){
    const item={name,pos,parent,id,children:[]}
    if(parent)parent.children.push(item)
    else roots.push(item)
    return item
  }
  subjects.forEach((subject,index)=>{
    const topics=S.topics.filter(t=>t.subject===subject)
    const modules=[...new Set(topics.map(t=>t.module))]
    const wins=topics.reduce((sum,t)=>sum+ev(t.id).wins,0)
    const scale=.67+Math.min(.53,Math.sqrt(wins)*.18)
    const x=(index-(subjects.length-1)/2)*6.4
    const z= Math.abs(x)*.17-1
    const base=new V(x,0,z)
    const offset=(dx,dy,dz)=>base.clone().addScaledVector(new V(dx,dy,dz),scale)
    const root=node(subject,offset(0,1.6,0))
    root.scale=scale
    shape('patch',0x55833c,offset(0,.03,0),2.3*scale,.05,1.6*scale)
    limb(base,offset(0,3.7,0),.5*scale,root)
    for(let i=0;i<6;i++){
      limb(offset(0,.7,0),offset(Math.cos(i)*1.25,.06,Math.sin(i)*1.25),.22*scale,root)
    }
    const colors=[[0x53892e,0x79b531,0xa3cf46],[0xd47929,0xea9c30,0xffc24a],[0x268574,0x40ab70,0x89ca59]][index%3]
    for(let i=0;i<11;i++){
      const angle=i*2.4
      const part=shape('crown',colors[i%3],offset(Math.cos(angle)*1.13,4.25+random()*.95,Math.sin(angle)*.97-.38),1.32*scale,1.13*scale,1.24*scale,root)
      part.rotation.y=angle
    }
    shape('crown',colors[2],offset(0,5.48,-.3),1.52*scale,1.24*scale,1.52*scale,root)
    modules.forEach((name,j)=>{
      const angle=modules.length===1?.65:(j/(modules.length-1)-.5)*2.68
      const end=offset(2.29*Math.sin(angle),3.12+j*.39,2.05*Math.cos(angle))
      const branch=node(name,end,root)
      limb(offset(0,1.55+j*.18,0),end,.23*scale,branch)
      shape('crown',colors[1],end,.62*scale,.49*scale,.58*scale,branch)
      const group=topics.filter(t=>t.module===name)
      group.forEach((t,k)=>{
        const spread=k-(group.length-1)/2
        const tip=end.clone().addScaledVector(new V(spread*1.27,.36+Math.abs(spread)*.3,.95),scale)
        const leaf=node(t.title,tip,branch,t.id)
        limb(end,tip,.11*scale,leaf)
        const evidence=ev(t.id)
        const tint=evidence.weak?0xff8139:evidence.status==='Teacher verified'?0xffca36:evidence.wins?0xc7ee50:0xafd7b3
        const radius=(.25+Math.min(evidence.wins,4)*.043)*scale
        const bud=shape('crown',tint,tip,radius,radius*1.2,radius,leaf)
        bud.rotation.z=.4
        shape('rock',colors[0],tip.clone().add(new V(.13,radius*1.1,0)),.24,.09,.13,leaf)
      })
    })
  })
  const dust = new THREE.BufferGeometry()
  dust.setAttribute('position',new THREE.Float32BufferAttribute(Array.from({length:140},()=>[(random()-.5)*width,random()*8,random()*9-4]).flat(),3))
  const motes=new THREE.Points(dust,new THREE.PointsMaterial({color:night?0xffe888:0xfffac5,size:.052}))
  scene.add(motes)
  const markers=$('#markers'), trail=$('#trail'), controls=$('#controls'), panel=$('#leaf')
  const focus=new V(0,2.6,0), target=focus.clone()
  let current=null, yaw=0, pitch=.27, distance=14, desired=14, zoom=1
  let frame, last=0, labels=[]
  function fit(){
    const w=canvas.clientWidth,h=canvas.clientHeight
    renderer.setSize(w,h,false)
    camera.aspect=w/h
    camera.updateProjectionMatrix()
    desired=current ? (current.id?4:current.parent?5.6:10.5*current.scale) : Math.max(13.8,width*1.55/camera.aspect)
    desired*=zoom
  }
  function button(parent,name,action,title=name){
    const el=document.createElement('button')
    el.textContent=name
    el.title=title
    el.setAttribute('aria-label',title)
    el.onclick=action
    parent.append(el)
    return el
  }
  function visit(item){
    current=item
    yaw=0
    pitch=item?.id ? .05 : .21
    zoom=1
    target.copy(item?.pos||new V(0,3.05,0))
    if(item&&!item.parent)target.y+=item.scale*1.55
    fit()
    if(still){distance=desired;focus.copy(target)}
    markers.replaceChildren()
    trail.replaceChildren()
    panel.replaceChildren()
    const path=[]
    for(let n=item;n;n=n.parent)path.unshift(n)
    button(trail,'Forest',()=>visit(null))
    for(const n of path)button(trail,'› '+n.name,()=>visit(n))
    const options=item?.id?item.parent.children:item?.children||roots
    labels=options.map(n=>({n,el:button(markers,n.name,()=>visit(n))}))
    $('.treeinfo').hidden=!!item
    $('.explore').hidden=!!item
    if(item?.id){
      const t=topic(item.id), e=ev(t.id), next=due(t.id)
      const description=document.createElement('span')
      description.textContent=t.title+' · '+status(e)+' · '+e.wins+(e.wins===1?' independent success':' independent successes')+(next?' · Review '+dateLabel(next.start):'')
      panel.append(description)
      button(panel,'AI Tutor',()=>go(1,t.id))
      if(t.mode==='practice')button(panel,'Practice',()=>go(4,t.id))
      button(panel,'Back',()=>visit(item.parent))
    }
  }
  function changeZoom(factor){
    zoom=THREE.MathUtils.clamp(zoom*factor,.36,2.2)
    fit()
  }
  button(controls,'+',()=>changeZoom(.8),'Zoom in')
  button(controls,'−',()=>changeZoom(1.25),'Zoom out')
  button(controls,'↺',()=>visit(current),'Reset view')
  button(controls,'‹',()=>visit(current?.parent||null),'Go back')
  let drag=null
  canvas.style.touchAction='none'
  canvas.onpointerdown=e=>{
    canvas.setPointerCapture(e.pointerId)
    drag={x:e.clientX,y:e.clientY,yaw,pitch,moved:false}
  }
  canvas.onpointermove=e=>{
    if(!drag)return
    const dx=e.clientX-drag.x,dy=e.clientY-drag.y
    if(Math.hypot(dx,dy)>4)drag.moved=true
    yaw=drag.yaw-dx*.009
    pitch=THREE.MathUtils.clamp(drag.pitch+dy*.008,-.23,1.25)
  }
  canvas.onpointercancel=()=>drag=null
  canvas.onpointerup=e=>{
    const click=drag&&!drag.moved
    drag=null
    if(!click)return
    const bounds=canvas.getBoundingClientRect()
    const ray=new THREE.Raycaster()
    ray.setFromCamera({x:(e.clientX-bounds.left)/bounds.width*2-1,y:1-(e.clientY-bounds.top)/bounds.height*2},camera)
    let n=ray.intersectObjects(targets,false)[0]?.object.userData.node
    if(!n)return
    while(n.parent && !current)n=n.parent
    if(current&&!current.parent&&n.id)n=n.parent
    visit(n)
  }
  canvas.onwheel=e=>{e.preventDefault();changeZoom(e.deltaY>0?1.12:.89)}
  canvas.onkeydown=e=>{
    if(e.key==='Escape')visit(current?.parent||null)
    else if(['+','=','-'].includes(e.key))changeZoom(e.key==='-'?1.2:.8)
    else if(e.key.startsWith('Arrow')){
      const step=e.key==='ArrowLeft'||e.key==='ArrowUp'?-1:1
      const dir=new V()
      camera.getWorldDirection(dir)
      if(['ArrowLeft','ArrowRight'].includes(e.key))dir.cross(up)
      else dir.negate()
      target.addScaledVector(dir.normalize(),step*.5)
    }else return
    e.preventDefault()
  }
  const observer=new ResizeObserver(fit)
  observer.observe(canvas)
  visit(null)
  distance=desired
  function paint(time){
    frame=requestAnimationFrame(paint)
    if(time-last<30 || document.hidden)return
    last=time
    focus.lerp(target,still?1:.19)
    distance+=(desired-distance)*(still?1:.2)
    camera.position.setFromSphericalCoords(distance,Math.PI/2-pitch,yaw).add(focus)
    camera.lookAt(focus)
    if(!still)motes.position.y=Math.sin(time*.00065)*.32
    renderer.render(scene,camera)
    const placed=[]
    for(const {n,el} of labels){
      const p=n.pos.clone().project(camera)
      const x=THREE.MathUtils.clamp((1+p.x)*canvas.clientWidth/2,el.offsetWidth/2+6,canvas.clientWidth-el.offsetWidth/2-6)
      let y=THREE.MathUtils.clamp((1-p.y)*canvas.clientHeight/2,90,canvas.clientHeight-99)
      while(placed.some(b=>Math.abs(x-b.x)<(b.w+el.offsetWidth)/2+6&&Math.abs(y-b.y)<35))y-=36
      placed.push({x,y,w:el.offsetWidth})
      el.style.left=x+'px'
      el.style.top=Math.max(100,y)+'px'
    }
  }
  paint(100)
  return {
    enter(){visit(roots.find(r=>r.name===topic(C)?.subject)||roots[0])},
    dispose(){
      cancelAnimationFrame(frame)
      observer.disconnect()
      Object.values(geometries).forEach(g=>g.dispose())
      materials.forEach(m=>m.dispose())
      motes.material.dispose()
      dust.dispose()
      renderer.dispose()
      renderer.forceContextLoss()
    }
  }
}
