const paths={
garden:'M12 22v-8C5 14 3 11 3 6q9 0 9 8 0-11 10-11 0 10-10 10M5 21q7-4 14 0',
chat:'M20 14v3a2 2 0 0 1-2 2H9l-6 3V7q0-3 3-3h6m6-3 1.6 4 3.4 1.4-3.4 1.4L18 12l-1.5-4.2L13 6.4 16.5 5ZM7 11h4m-4 4h8',
map:'M2 6l6-3 8 3 6-3v15l-6 3-8-3-6 3zM8 3v15m8-12v15',
calendar:'M5 5h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V7q0-2 2-2ZM7 3v4m10-4v4M3 10h18M8 14h1m4 0h1m-6 3h1',
book:'M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14',
chart:'M4 20v-6h3v6zm7 0V9h3v11zm7 0V4h3v16z',
people:'M14 21v-2q0-4-6-4t-6 4v2m10-14a4 4 0 1 1-8 0 4 4 0 1 1 8 0m4-3q6 3 0 7m2 4q4 1 4 6',
settings:'M9 4l1-2h4l1 2 3 2 2-.2 2 4-2 2 2 3-2 4-3-.5-2 1.5-1 2h-4l-1-2-3-2-2 1-2-4 2-3-2-2 2-4 3 .3zM16 12a4 4 0 1 1-8 0 4 4 0 0 1 8 0',
bell:'M4 17q2-3 2-8a6 6 0 0 1 12 0q0 5 2 8zM10 20q2 3 4 0',
arrow:'M4 12h16m-6-6 6 6-6 6',right:'M9 6l6 6-6 6',down:'M6 9l6 6 6-6',expand:'M9 4H4v5m11-5h5v5M4 15v5h5m6 0h5v-5',close:'M5 5l14 14M5 19 19 5',menu:'M3 5h18M3 12h18M3 19h18',clock:'M12 7v5l4 2M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0',shield:'M12 2l9 4q0 13-9 16Q3 19 3 6zM8 12l3 3 5-6',plus:'M4 12h16M12 4v16',leaf:'M4 18Q1 5 20 3q1 20-16 15Zm-2 4L14 10'}
function icon(k,size=19){return '<svg aria-hidden="true" width="'+size+'" height="'+size+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="'+paths[k]+'"/></svg>'}
function pixel(k,size=36){
 const shapes={
 logo:['          ###','         #llg#','  ####  #llgg#',' #lllg##llgg#','#llgggg#ggg#',' #gggg## ##','  #### #','       #','     ## #','   ##bbbbb##','  #boobbbbb#','  ##########'],
 sun:['     y','  y  y  y','   ooooo','  oyyyyyo','  oywwyyo','yyoywyyyoyy','  oyyyyyo','  oyyyyyo','   ooooo','  y  y  y','     y'],
 avatar:['   #####','  #bbbb##',' #bbobbbb#',' #bbbbb#b#',' #b#sss#b#',' #s#ss#sb#',' #ssssssb#',' #bsrrsb##',' ##gssgg#','  #ggggg#'],
 book:['  ####   ####',' #wwww###wwww#','#r#wwww#wwww#r#','#r#wttw#wttw#r#','#r#wwww#wwww#r#','#r#wttw#wttw#r#','#r#wwww#wwww#r#','#r#####g#####r#',' ######r######','      ###'],
 pencil:['        ##','       #rr#','      #rrr#','     #wwr#','    #yyw#','   #yyo#','  #yyo#',' #yyo#',' #ss#',' ###'],
 flask:['   ######','    #ww#','    #wt#','    #wt#','   #wwtt#','  #tttttt#',' #uxxuxuuu#','#uxwxuuxxu#','#xxxxxxxxx#',' #########'],
 clock:['   #####','  #wwwww#',' #www#www#','#wwww#wwww#','#wwww#wwww#','#wwwww##ww#',' #wwwwwww#','  #wwwww#','   #####']}
 const p={'#':'#293d29',g:'#579339',l:'#a2d846',b:'#75442e',o:'#df9025',y:'#ffce42',w:'#fffbe2',r:'#d45c39',t:'#bedbdf',s:'#ffc58d',x:'#447eaa',u:'#65c7e5'}
 let a=shapes[k]||shapes.logo
 return '<svg aria-hidden="true" width="'+size+'" height="'+size+'" shape-rendering="crispEdges" viewBox="0 0 '+Math.max(...a.map(l=>l.length))+' '+a.length+'">'+a.map((s,y)=>[...s].map((v,x)=>p[v]?'<rect x="'+x+'" y="'+y+'" width="1" height="1" fill="'+p[v]+'"/>':'').join('')).join('')+'</svg>'
}
