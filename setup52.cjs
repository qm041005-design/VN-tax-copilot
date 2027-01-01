const fs=require("node:fs"), crypto=require("node:crypto");
const rand=()=>crypto.randomBytes(24).toString("hex");
const roles={chuyenvien:"researcher",thamdinh:"reviewer",quantri:"admin",kiemtoan:"auditor"};
function user(id,role,pw){
 const salt=crypto.randomBytes(16);
 return id+":thtax:"+role+":pbkdf2_sha256.600000."+salt.toString("hex")+"."+crypto.pbkdf2Sync(pw,salt,600000,32,"sha256").toString("hex")
}
if(!fs.existsSync(".env")){
 const values={POSTGRES_PASSWORD:rand(),AUTH_SECRET:rand(),TH_SSO_DB_PASSWORD:rand(),TH_SSO_ADMIN_PASSWORD:rand()}, users=[];
 for(const [id,role] of Object.entries(roles)){
   const pw=rand().slice(0,16)+"Az9!";
   values["LOCAL_"+role.toUpperCase()+"_PASSWORD"]=pw;
   values["TH_DEMO_"+role.toUpperCase()+"_PASSWORD"]=rand().slice(0,16)+"Az9!";
   users.push(user(id,role,pw))
 }
 values.AUTH_USERS=users.join(",");
 fs.writeFileSync(".env",fs.readFileSync(".env.example","utf8").replace(/^(\w+)=.*$/gm,(s,k)=>Object.hasOwn(values,k)?k+"="+values[k]:s),{flag:"wx",mode:0o600})
}
let cfg=fs.readFileSync(".env","utf8");
if(!/^COMPOSE_PROJECT_NAME=thtax52\s*$/m.test(cfg))throw Error("Sai project Docker. Can thtax52");
const updated=cfg.replace(/^AUTH_USERS=([^\r\n]+)/m,(_,line)=>{
 const users=line.split(",");
 for(const role of Object.values(roles)){
   const id="demo-"+role;
   if(!users.some(u=>u.startsWith(id+":")))users.push(user(id,role,rand()))
 }
 return "AUTH_USERS="+users.join(",")
});
if(cfg!==updated)fs.writeFileSync(".env",updated);
