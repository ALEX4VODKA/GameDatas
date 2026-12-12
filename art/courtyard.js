// Used by packaged courtyard themes. All positions use the game's logical pixels.
function drawCourtyard(art, now) {
  const { sky, haze, leaf, water, wood } = courtyard;
  const { camera, cameraY } = game;
  const { spans } = map;
  const grad = context.createLinearGradient(0, cameraY, 0, cameraY+136);
  grad.addColorStop(0, sky);
  grad.addColorStop(1, haze);
  fill(grad, camera, cameraY, 320, 256);
  const sun = 244 - Math.round(camera/6);
  const halo = context.createRadialGradient(camera+sun,34,10,camera+sun,34,63);
  halo.addColorStop(0,"#fffbd5b0");
  halo.addColorStop(1,"#fffbd500");
  fill(halo,camera+sun-63,-29,126,126);
  for (let y=-13; y<=13; y++) {
    const r = Math.round(Math.sqrt(180-y*y));
    fill("#ffffe5",camera+sun-r,34+y,r*2,1);
  }
  for (let i=0; i<7; i++) {
    const x = (i*93 + 450 - Math.floor(camera/5))%390 - 42 + camera;
    const y = 18 + (i*47)%44;
    fill("#fffeeab8",x,y,48,2);
    fill("#fffeeab8",x+10,y-3,27,3);
    fill("#fffeeab8",x+14,y-5,12,2);
  }
  for (let i=0;i<3;i++) {
    for (let dx=0;dx<320;dx+=2) {
      const x = camera+dx;
      const t = dx + Math.floor(camera*(i+1)*.19);
      const y = Math.floor(61+i*24 + Math.sin(t/40+i*5)*13 + Math.cos(t/13)*5 + Math.sin(t/4)*2);
      fill([water+"55", leaf+"75", leaf][i],x,y,2,200);
      if (i===2 && dx%6===0) pine(x,y+4,12+t%13,leaf);
    }
  }
  fill(water,camera,144,320,220);
  for(let i=0;i<240;i++) {
    const x = (i*67+Math.floor(now/590) + 640 - camera/2)%340-10;
    fill(i%3 ? "#ffffff58" : "#326e6438",camera+x,144+i*43%169,2+i%12,1);
  }

  // Raised paving and timber crossings follow each column of the actual collision map.
  const bridge = x => (x>=10 && x<=12) || (x>=35 && x<=37) || (x>=43 && x<=46);
  for (let x=Math.max(2,camera/16-1); x<=Math.min(55,camera/16+21); x++) {
    const [top, bottom] = spans[x];
    const px=x*16, py=top*16, edge=(bottom+1)*16;
    if (bridge(x)) {
      fill("#714535",px+3,edge,4,24);
      fill("#f2bc72",px+4,edge,1,22);
      fill("#613a2b",px,py,16,edge-py+4);
      for (let dx=0;dx<16;dx+=4) {
        fill((dx+x)%3? "#d89959" : "#e7ae6c",px+dx,py,3.6,edge-py);
        fill("#ffcc8d",px+dx,py,.7,edge-py);
        for (const yy of [py+2,edge-3]) fill("#855039",px+dx+1,yy,1,1);
      }
      for (const y of [py-6,edge-2]) {
        fill(wood,px,y,16,2);
        fill("#713827",px+4,y-3,3,10);
        fill("#ffcc6d",px+4,y-3,3,2);
      }
    } else {
      fill("#643e32",px,py-3,16,edge-py+5);
      const paving = sprites.inn_paving;
      if (paving.naturalWidth) {
        for(let y=top;y<=bottom;y++) {
          const sx = (x*3+y*7)%5;
          const sy = (x*11+y*5)%7 === 0 ? 0 : .44;
          context.drawImage(paving, sx*paving.naturalWidth/10, sy*paving.naturalHeight,
            paving.naturalWidth/2, paving.naturalHeight/2, px,y*16,16,16);
        }
      }
      fill(art.tint+"14",px,py,16,edge-py);
      fill("#743d253b",px,py,16,3);
      fill("#ffeba5",px,edge-1,16,1);
      // Divide the wall into self-aligned slivers on stair steps.
      const wall = sprites.inn_wall;
      if (wall.naturalWidth) {
        const sw = wall.naturalWidth/3;
        context.drawImage(wall,(x%3)*sw,0,sw,wall.naturalHeight,px,edge,16,29);
      }
      fill("#28584733",px,edge+29,16,3);
    }
    if ([3,9,13,18,23,26,34,38,42,47,54].includes(x)) {
      fill("#6b3925",px+7,py-17,2,18);
      fill("#553623",px+3,py-18,10,9);
      fill("#ffd269",px+4,py-17,8,7);
      fill("#fff3b4",px+6,py-16,4,5);
      fill(wood,px+2,py-19,12,2);
      aura(px+8,py-13,16,art.light+"69");
    }
    if (art.weather !== "none") {
      for(let i=0;i<5;i++) {
        const dy=(x*17+i*41+Math.floor(now/(42+i*7)))%252;
        const snow=art.weather==="snow";
        fill(snow?"#ffffffda":art.light,px+(i*7+Math.floor(now/270))%16,cameraY+(snow?dy:252-dy),1,1);
      }
    }
  }
  // Only unoccupied scenery is sampled. Actors, drops, gates and UI are live objects.
  const halls = [
    ["store", 0,7,78,40], ["tea", 78,7,50,40], ["bench", 208,16,82,35],
    ["bamboo",304,20,32,22], ["store",432,29,96,45], ["tea",624,40,48,33],
    ["bench",768,50,68,33], ["bamboo",836,53,48,27]
  ];
  for (const [part,x,col,w,h] of halls) {
    if (x+w<camera || x>camera+320) continue;
    const y = spans[col][0]*16;
    for (let left=x; left<x+w;) {
      const index = Math.floor(left/16);
      const width = Math.min(x+w,(index+1)*16)-left;
      const gap = (spans[index]?.[0] ?? 10)*16-y;
      if (gap>0) {
        context.save();
        context.beginPath();
        context.rect(left,y,width,gap);
        context.clip();
        for(let dy=0;dy<gap;dy+=24) sprite("inn_wall",x,y+dy,w,24);
        context.restore();
      }
      left+=width;
    }
    sprite("inn_"+part,x,y-h,w,h);
    fill("#57361c33",x,y,w,1);
  }
  for(const x of [5,40]) {
    const y=spans[x][0]*16;
    fill("#512a1e",x*16-1,y-28,14,17);
    context.drawImage($("emblem"),x*16,y-27);
    fill("#ffd378",x*16,y-14,12,1);
  }
  for (const x of [10,35,44]) {
    if (!blockedStage(x)) continue;
    const [top,bottom]=spans[x];
    for(let y=top*16;y<(bottom+1)*16;y+=5) fill("#75351bba",x*16,y,2,3);
  }
}
