// Static proof reader wrapper. No cron, database or ingestion secret binding.
export default {async fetch(request,env){
 const url=new URL(request.url);
 if(url.pathname==='/config.json'){
  const origin=new URL(env.PUBLIC_FACTS_ORIGIN);
  if(origin.protocol!=='https:'||origin.pathname!=='/'||origin.search||origin.hash)return new Response('Invalid facts origin',{status:503});
  return Response.json({facts_origin:origin.origin,stop_at:env.STOP_AT,synthetic:true},{headers:{'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'}});
 }
 return env.ASSETS.fetch(request);
}};
