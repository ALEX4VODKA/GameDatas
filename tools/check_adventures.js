// Run in the game page (browser console or CDP). Only local presets by default.
async function checkAdventures(id, branch = 0, prompt = "") {
  const check = (ok, message) => {
    if (!ok) throw Error(message+" "+JSON.stringify({id,branch,stage:game.journey?.stage,at:game.player.at,status:$("creation-status").textContent}));
  };
  const action = name=>document.querySelector('[data-action="'+name+'"]').click();
  const wait = ms=>new Promise(done=>setTimeout(done,ms));
  if (prompt) {
    $("creator-template").value = id;
    $("creation-prompt").value = prompt;
    $("generate-level").click();
    for (let i=0;i<540 && $("generate-level").disabled;i++) await wait(100);
    check(game.id==="generated" && $("creation-status").textContent.includes("已生成"),"generate");
  } else {
    $("adventure-choice").value=id;
    $("play-adventure").click();
  }
  const {steps,start,finish} = game.level.journey;
  check(!id || game.level.template===id,"wrong template");
  check(!game.level.key && !game.level.gate,"unexpected gate");
  const info = [game.level.template,game.level.art.scene,game.level.title,branch,$("creation-status").textContent];
  const stepTo = next=>action(Object.keys(directions).find(d=>equal(add(game.player.at,directions[d]),next)));
  function approach(at) {
    for (let i=0;i<120 && distance(at,game.player.at)>1;i++) {
      const next=searchGrid(game.player.at,p=>equal(at,p)||!solid(p)).get(positionId(at));
      check(next,"unreachable "+at);
      stepTo(next);
    }
    check(distance(at,game.player.at)===1,"not adjacent");
  }
  let battles=0,interactions=0;
  for (let i=0;i<15 && !game.outcome;i++) {
    const stage=game.journey.stage;
    const step=steps[stage];
    if (steps.at(-1)==="finish" && start.name===finish.name) {
      const departed=stage>steps.indexOf("start");
      check(journeyStops().includes(departed ? finish : start) && !journeyStops().includes(departed ? start : finish),"travelling contact");
    }
    if (game.level.template==="watch") check(solid([27,10])===(stage<4),"bridge state");
    if (game.level.template==="sluice") check(solid([26,10])===(stage<2),"sluice state");
    draw(performance.now());
    if (game.enemy) {
      const enemy=game.enemy;
      check(step.startsWith("fight:"),"unexpected fight");
      approach(enemy.at);
      action("interact");
      check(game.journey.stage===stage && $("dialogue").hidden,"skipped fight");
      stepTo(enemy.at);
      for (let hit=0;hit<10 && game.enemy===enemy;hit++) {
        action("attack");
        draw(performance.now());
        await wait(250);
      }
      check(game.enemy!==enemy,"stuck in fight");
      battles++;
    } else {
      const choices=activeJourneyStops();
      const target=choices[branch]||choices[0];
      approach(target.at);
      action("interact");
      check(!$("dialogue").hidden && $("speaker").textContent===target.name,"interaction");
      action("interact");
      if (step==="start" && game.level.reply) {
        check($("speaker").textContent==="我" && !$("dialogue").hidden,"reply");
        action("interact");
      }
      if (step==="choose") check(branch ? game.journey.shield : game.weapon.damage===2,"missing bonus");
      if (step==="both" && choices.length===2) {
        action("interact");
        check(game.journey.stage===stage && $("dialogue").hidden,"duplicate lever");
      }
      interactions++;
    }
  }
  check(game.outcome==="won" && !$("stage-clear").hidden && battles>0 && interactions>0,"completion");
  $("replay-level").click();
  check(game.weapon.damage===1 && !game.journey.shield && !game.journey.stage && !game.journey.visited.size && !game.outcome,"restart");
  return [...info,battles,interactions];
}
