function sky(hour){return hour<5||hour>=19?'Night':hour<10?'Morning':hour<17?'Daytime':'Evening'}
let frame
function landscape(el,stage,mode,still){
 cancelAnimationFrame(frame)
 const w=el.width=600,h=el.height=198,ctx=el.getContext('2d')
 const base=document.createElement('canvas');base.width=w;base.height=h
 let g=base.getContext('2d'),seed=73
 function r(n){seed=(seed*16807)%2147483647;return Math.floor(seed/2147483647*n)}
 function b(x,y,W,H,c){g.fillStyle=c;g.fillRect(Math.round(x),Math.round(y),Math.ceil(W),Math.ceil(H))}
 function oval(x,y,a,d,c){for(let j=-d;j<=d;j++){let l=Math.round(a*Math.sqrt(1-j*j/d/d));b(x-l,y+j,2*l+1,1,c)}}
 function line(x,y,X,Y,c,size=1){let n=Math.max(Math.abs(X-x),Math.abs(Y-y));for(let j=0;j<=n;j++)b(x+(X-x)*j/n,y+(Y-y)*j/n,size,size,c)}
 const night=mode=='Night',warm=mode=='Evening',dawn=mode=='Morning'
 const palette=night?['#19244e','#485a99','#a0a3d1']:warm?['#958dc4','#ffa584','#ffe494']:dawn?['#8bc9df','#ffe1ae','#fff4ca']:['#63bcea','#a7e2f6','#fff8ce']
 let grad=g.createLinearGradient(0,0,0,116);palette.forEach((v,i)=>grad.addColorStop(i/2,v));b(0,0,w,h,grad)
 if(night)for(let i=0;i<150;i++)b(r(w),r(89),1,1,'#fbf7ce')
 let sy=night?29:warm?65:38
 for(let i=4;i>=0;i--)oval(433,sy,12+i*6,12+i*6,i?'#fffac523':'#fffad1')
 for(let i=0;i<17;i++){
 let x=r(630)-30,y=12+r(63)
 for(let j=0;j<8;j++){let a=5+r(22);oval(x+r(53),y-r(4),a,2+r(7),night?'#606499':warm?'#ffdac2':'#fffef1')}
 b(x-11,y+5,81,2,night?'#8886ae':'#fffae7');b(x-24,y+9,37,1,'#ffffffa0')
 }
 for(let k=0;k<3;k++){
 let noise=0
 for(let x=0;x<w;x++){
 noise=.83*noise+r(3)-1
 let y=60+k*18+Math.abs(((x+40*k)%117)-58)*(.55-k*.13)+Math.sin(x/22+k)*8+noise
 b(x,y,1,124-y,['#98b7cb','#779fb1','#598e92'][k])
 if(!k&&y<78)b(x,y,1,Math.max(0,72-y+r(7)),'#fffaee')
 if(k==2)b(x,y-r(6),1,9,'#56898a')
 }}
 b(0,116,w,41,'#65b9c5')
 for(let j=0;j<520;j++)b(r(w),116+r(33),r(20),1,['#85d4d2','#ade3d5','#53a6b6','#fff3bf'][r(4)])
 function pine(x,y,s){
 b(x-1,y-s,2,s,'#674c38')
 for(let j=1;j<s;j++){let a=j*.18*(1+j%(s/4)/s*2);b(x-a,y-s+j,a*2+1,1,'#265e59');b(x-a,y-s+j,a,1,'#418064')}
 }
 for(let x=0;x<w;x++){
 let y=125+Math.sin(x/45)*6+Math.cos(x/32)*5
 if(x>130&&x<478)continue
 b(x,y,1,26,'#85b955')
 if(!r(4))pine(x,y,7+r(20))
 }
 for(let x=0;x<w;x++){
 let y=139+Math.sin(x/29)*5+Math.cos(x/50)*4+r(2)
 b(x,y,1,72,'#80b442');b(x,y,1,7,'#b8d854')
 }
 for(let i=0;i<4000;i++){
 let x=r(w),y=145+r(55)
 b(x,y,1+r(5),1,['#508935','#a2cc46','#bfd956','#679f35'][r(4)])
 }
 // Winding dirt trail
 for(let j=0;j<52;j++){
 let a=7+j*.48,x=305+Math.sin(j/10)*26
 b(x-a,147+j,a*2,1,'#d69855');b(x-a+r(6),147+j,a*2-6,1,'#f3c879')
 for(let i=0;i<4;i++)b(x+r(a*2)-a,147+j,3,1,'#e5ae64')
 }
 function cottage(x,y){
 b(x,y,39,23,'#633d34');b(x+2,y+2,35,18,'#ffde93')
 b(x+27,y-20,6,15,'#794639');b(x+26,y-21,8,3,'#a2593d')
 for(let j=0;j<19;j++){
 b(x+12-j,y-17+j,16+j*2,2,'#633642');b(x+13-j,y-17+j,12+j*2,1,['#d75a31','#fa8144','#b84230'][j%3])
 }
 b(x+16,y+7,8,15,'#82442c')
 for(let i of [4,27]){b(x+i,y+6,8,9,'#6f4737');b(x+i+1,y+7,6,6,'#fff9a3');b(x+i+3,y+7,1,6,'#975436')}
 }
 cottage(482,109)
 for(let x of [2,24,47,569,589,543,82,522])pine(x,144,38+r(56))
 for(let x of [199,357,451]){
 for(let i=0;i<2;i++){b(x,137+i*6,49,4,'#794a2c');b(x,137+i*6,49,1,'#edb46d')}
 for(let i=0;i<4;i++){b(x+i*16,133,4,16,'#875035');b(x+i*16,133,2,14,'#e0a457')}
 }
 function clump(x,y,s,p){
 oval(x,y,s,Math.ceil(s*.74),p[0])
 for(let i=0;i<65;i++){
 let dx=r(s*2)-s,dy=r(s*1.35)-s*.7
 if(dx*dx+dy*dy*1.9>s*s)continue
 let a=2+r(s*.32),k=Math.max(0,Math.min(3,Math.floor(1.8-dy/s*2.3-dx/s*.6+r(2))))
 oval(x+dx,y+dy,a,Math.ceil(a*.77),p[k])
 for(let j=0;j<5;j++)b(x+dx+r(a*2)-a,y+dy-r(a),2+r(3),2,p[k+1])
 }}
 const greens=['#194e3d','#236534','#3f882e','#71ac28','#aed43b']
 for(let i=0;i<38;i++){let x=r(120);clump(i%2?x:w-x,150+r(54),8+r(17),greens)}
 for(let i=0;i<220;i++){
 let x=r(w),y=151+r(46)
 if(Math.abs(x-300)<62)continue
 b(x,y,1,4,'#347230');b(x-1,y,3,2,['#fff4c7','#ffc62d','#ff9071','#ffcd53'][r(4)])
 }
 oval(300,151,54,7,'#497833');oval(300,150,34,5,'#335a31')
 let s=[0,.14,.26,.42,.64,.88,1,1.06][stage]
 function wood(x,y,X,Y,a){
 for(let [f,c] of [[1,'#492933'],[.82,'#86432a'],[.51,'#af5c31'],[.18,'#df8c48']]){
 let n=Math.max(1,Math.round(a*f*s))
 line(300+x*s-n/2,150-y*s,300+X*s-n/2,150-Y*s,c,n)
 }}
 if(!stage)oval(300,148,4,3,'#81482a')
 else{
 for(let i of [-1,1]){
 wood(0,46,39*i,66,11);wood(39*i,66,53*i,91,6);wood(26*i,60,22*i,90,6)
 wood(0,9,32*i,0,8);wood(0,15,16*i,0,10)
 }
 wood(0,11,-3,36,26);wood(-3,36,4,79,20);wood(4,79,-3,111,12)
 for(let i of [-1,1]){wood(0,12,20*i,1,9);wood(0,8,9*i,-2,6)}
 for(let j=0;j<27;j++){let y=6+r(35);b(300+(r(13)-7)*s,150-y*s,1,1+r(6)*s,'#623329')}
 for(let [x,y,a] of [[0,86,39],[-50,80,25],[51,81,24],[-30,97,32],[32,100,29],[0,117,30],[-17,76,22],[22,79,20],[-6,100,20]]){
 clump(300+x*s,150-y*s,Math.max(2,Math.round(a*s)),greens)
 }
 for(let i=0;i<stage*4;i++){
 let x=300+(r(112)-56)*s,y=150-(68+r(36))*s
 b(x,y,3,3,'#ffbb42');b(x,y,2,2,'#fff490')
 }
 for(let [x,y] of [[-43,71],[28,88],[50,72],[-12,95],[4,75],[-30,112],[19,112]].slice(0,stage)){
 x=300+x*s;y=150-y*s
 b(x,y-4,1,4,'#63301f');oval(x,y,3,3,'#a33724');oval(x-1,y-1,2,2,'#fa6430');b(x-2,y-2,2,1,'#ffda8c')
 }
 }
 for(let i=0;i<20;i++)clump(i%2?r(42):w-r(42),r(42)-9,15+r(23),greens)
 if(night||warm||dawn)b(0,0,w,h,night?'#12174880':warm?'#fa683422':'#ffe86415')
 if(night){b(487,116,6,6,'#ffdf77');b(510,116,6,6,'#ffdf77')}
 g=ctx
 let last=-100
 function animate(t){
 if(!el.isConnected)return
 if(t-last>80){
 last=t;g.drawImage(base,0,0)
 for(let i=0;i<6;i++){
 let y=(i*27+t*.011)%86
 b(268+i*13+Math.sin(t/610+i)*8,67+y,2,1,'#e2bb42')
 }
 for(let i=0;i<18;i++){
 let x=(i*87+t*.004)%600,y=102+Math.sin(i*86)*52+Math.sin(t/750+i)*5
 if(night){oval(x,y,3,3,'#fff76139');b(x,y,1,1,'#fffd8e')}
 else if(i<5){x=130+i*11+t*.005%130;y=49+Math.sin(i*54)*8;let d=Math.round(Math.sin(t/260+i)*2);line(x-3,y-d,x,y,'#415465');line(x,y,x+3,y-d,'#415465')}
 else{b(x,y,1,3,'#582e25');let a=Math.sin(t/120+i)>0?2:1;b(x-a,y-1,a,2,'#fff490');b(x+1,y-1,a,2,'#fff490')}
 }}
 if(!still)frame=requestAnimationFrame(animate)
 }
 animate(0)
}
