import { createHash } from 'node:crypto';
export const digest = bytes => createHash('sha256').update(bytes).digest('hex');
// Independent consumer: never imports publisher code. Transport is injected for fault testing.
export class Reader {
  constructor(get) { this.get=get; this.state={facts:null,analytics:null,status:'Unavailable'}; this.serial=0; }
  async object(ref) {
    if (!ref || !/^objects\/[a-zA-Z0-9._-]+\.json$/.test(ref.path)) throw Error('unsafe artifact path');
    const bytes=await this.get(ref.path,{cache:'no-store'});
    if(digest(bytes)!==ref.sha256) throw Error('artifact checksum');
    return JSON.parse(bytes);
  }
  async refresh() {
    const serial=++this.serial;
    try {
      const fm=JSON.parse(await this.get('facts-manifest.json',{cache:'no-store'}));
      if(fm.schema!=='foundation-facts/1'||!Number.isSafeInteger(fm.facts_revision)) throw Error('facts schema');
      const facts=await this.object(fm.artifact);
      if(serial!==this.serial) return this.state;
      if(this.state.facts && fm.facts_revision<this.state.facts.revision) throw Error('facts rollback');
      this.state={...this.state,facts:{revision:fm.facts_revision,data:facts,manifest:fm},status:'Analytics Pending'};
      try {
        const m=JSON.parse(await this.get('manifest.json',{cache:'no-store'}));
        if(m.schema!=='foundation-public/1'||m.facts_revision!==fm.facts_revision||m.facts_sha256!==fm.facts_sha256) throw Error('analytics revision');
        if(JSON.stringify(m.official_field)!==JSON.stringify(fm.official_field)) throw Error('official field');
        const objects={};
        for(const k of ['facts','official','standard','momentum']) objects[k]=await this.object(m.artifacts[k]);
        for(const k of ['official','standard','momentum']) if(objects[k].facts_revision!==fm.facts_revision || JSON.stringify(objects[k].official_field)!==JSON.stringify(fm.official_field)) throw Error('model facts mismatch');
        if(m.artifacts.facts.sha256!==fm.facts_sha256) throw Error('facts object mismatch');
        if(serial!==this.serial) return this.state;
        this.state={facts:this.state.facts,analytics:{manifest:m,objects},status:'Current'};
      } catch { if(serial===this.serial) this.state.status='Analytics Pending'; }
    } catch { if(serial===this.serial) this.state.status=this.state.facts?'Offline Or Invalid · Last Verified Facts':'Unavailable'; }
    return this.state;
  }
}
// Lifecycle adapter: foreground wake-up + bounded polling, with explicit teardown.
export function attachFreshness(reader, events, timers=globalThis, interval=30000) {
  const wake=()=>reader.refresh(); events.addEventListener('visibilitychange',wake);
  const id=timers.setInterval(wake,interval); wake();
  return ()=>{events.removeEventListener('visibilitychange',wake);timers.clearInterval(id);};
}
// One selector drives both destinations. Known official membership survives absent schedule data.
export function nextGame(team, facts) {
  const games=(facts.games||[]).filter(g=>!g.completed&&[g.home,g.away].includes(team));
  games.sort((a,b)=>(a.sequence??Infinity)-(b.sequence??Infinity)||String(a.game_id).localeCompare(String(b.game_id)));
  if(games.length) return {game:games[0],kickoff:games[0].start_date||'Date And Kickoff Not Yet Announced'};
  return {game:null,status:(facts.official_field||[]).includes(team)?'CFP Game Not Yet Listed':'No Remaining Scheduled Games'};
}
export const homeNextGame=nextGame, teamsNextGame=nextGame;
