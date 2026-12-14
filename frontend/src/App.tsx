import { useEffect, useState } from 'react'
import { BrowserRouter, NavLink, Route, Routes, useNavigate } from 'react-router-dom'
import { Activity, AlertTriangle, BarChart3, Bot, Boxes, CircleUserRound, FlaskConical, Gauge, GitBranch, LayoutDashboard, LogOut, Menu, Network, Play, ShieldCheck, Siren, SlidersHorizontal, Sparkles } from 'lucide-react'
import './App.css'

const API = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

interface RenderStatus {
  status?: string
  latest_deployed_commit?: string
  latest_deployment_timestamp?: string
  failure_message?: string
  message?: string
}

interface DeploymentStatus {
  github: unknown
  render: Record<string, RenderStatus>
}

interface RemoteVerification {
  remote_commit?: string
  remote_commit_timestamp?: string
  matches_local?: boolean
}

async function api(path: string, options: RequestInit = {}) {
  const token = localStorage.getItem('cyber_token')
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}), ...options.headers },
  })
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    const message = body?.error?.message || body?.detail || `Request failed (${response.status})`
    if (response.status === 401 && path !== '/api/auth/login') {
      localStorage.removeItem('cyber_token')
      localStorage.removeItem('cyber_user')
      window.dispatchEvent(new Event('cyber-auth-expired'))
    }
    throw new Error(message)
  }
  return response.json()
}

function Login({ onLogin }: { onLogin: (user: any) => void }) {
  const [email, setEmail] = useState('admin@cybertwin.ai')
  const [password, setPassword] = useState('admin123')
  const [error, setError] = useState('')
  const navigate = useNavigate()
  const submit = async (event: React.FormEvent) => {
    event.preventDefault()
    setError('')
    try {
      const data = await api('/api/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) })
      localStorage.setItem('cyber_token', data.access_token)
      onLogin(data.user)
      navigate('/')
    } catch { setError('Login failed. Check the credentials and API connection.') }
  }
  return <main className="login-page"><section className="login-panel"><div className="brand-lockup"><ShieldCheck size={38}/><div><b>CYBER TWIN</b><span>AI SECURITY PLATFORM</span></div></div><form onSubmit={submit}><p className="eyebrow">SECURE ACCESS</p><h1>Command Center</h1><label>Email address<input value={email} onChange={e => setEmail(e.target.value)} type="email" required /></label><label>Password<input value={password} onChange={e => setPassword(e.target.value)} type="password" required /></label>{error && <div className="error">{error}</div>}<button className="primary wide" type="submit">Sign in <ShieldCheck size={18}/></button><div className="demo-credentials">Demo: admin@cybertwin.ai / admin123</div></form></section><aside className="login-visual"><div className="radar"><div/><span/><span/><span/></div><p>AI-DRIVEN DIGITAL TWIN</p></aside></main>
}

function Metric({ icon: Icon, label, value, tone = 'blue' }: { icon: any, label: string, value: string | number, tone?: string }) {
  return <article className="metric"><div className={`metric-icon ${tone}`}><Icon size={20}/></div><div><span>{label}</span><strong>{value}</strong></div></article>
}

function TrendChart({ data }: { data: Array<{ t: string, risk: number, threat: number }> }) {
  const width = 640
  const height = 220
  const left = 38
  const right = 16
  const top = 12
  const bottom = 28
  const chartWidth = width - left - right
  const chartHeight = height - top - bottom
  const x = (index: number) => left + index * chartWidth / (data.length - 1)
  const y = (value: number) => top + chartHeight - value / 60 * chartHeight
  const points = (key: 'risk' | 'threat') => data.map((item, index) => `${x(index)},${y(item[key])}`).join(' ')
  const area = `${left},${top + chartHeight} ${points('risk')} ${left + chartWidth},${top + chartHeight}`
  return <svg viewBox={`0 0 ${width} ${height}`} style={{ width: '100%', height: '100%' }} role="img" aria-label="Detection and risk trend chart">
    <defs><linearGradient id="risk" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#58a6ff" stopOpacity=".28"/><stop offset="95%" stopColor="#58a6ff" stopOpacity="0"/></linearGradient></defs>
    {[0, 15, 30, 45, 60].map(value => <g key={value}><line x1={left} y1={y(value)} x2={left + chartWidth} y2={y(value)} stroke="#1d2b3f"/><text x={left - 8} y={y(value) + 3} fill="#718096" fontSize="10" textAnchor="end">{value}</text></g>)}
    {data.map((item, index) => <text key={item.t} x={x(index)} y={height - 7} fill="#718096" fontSize="10" textAnchor="middle">{item.t}</text>)}
    <polygon points={area} fill="url(#risk)"/>
    <polyline points={points('risk')} fill="none" stroke="#58a6ff" strokeWidth="2"/>
    <polyline points={points('threat')} fill="none" stroke="#a78bfa" strokeWidth="2"/>
  </svg>
}

function Dashboard() {
  const [data, setData] = useState<any>(null)
  const [error, setError] = useState('')
  useEffect(() => { api('/api/dashboard').then(setData).catch(e => setError(String(e))) }, [])
  if (error) return <div className="error">Unable to load dashboard: {error}</div>
  if (!data) return <div className="loading">Loading command center...</div>
  const trend=[{t:'08:00',risk:32,threat:18},{t:'10:00',risk:38,threat:26},{t:'12:00',risk:31,threat:21},{t:'14:00',risk:49,threat:37},{t:'16:00',risk:42,threat:29},{t:'18:00',risk:36,threat:24}]
  return <><header className="page-header"><div><p className="eyebrow">OPERATIONS OVERVIEW</p><h1>Security Command Center</h1></div><button className="status-button"><span/> SYSTEMS OPERATIONAL</button></header><section className="metric-grid"><Metric icon={Network} label="Virtual Assets" value={data.total_assets}/><Metric icon={Play} label="Active Simulations" value={data.active_simulations} tone="cyan"/><Metric icon={Siren} label="Detected Threats" value={data.detected_threats} tone="red"/><Metric icon={Gauge} label="Security Score" value={`${data.network_security_score}%`} tone="green"/></section><section className="dashboard-grid"><article className="panel trend-panel"><div className="panel-head"><div><p>THREAT INTELLIGENCE</p><h2>Detection & Risk Trends</h2></div><button className="icon-button"><SlidersHorizontal size={17}/></button></div><div className="chart"><TrendChart data={trend}/></div></article><article className="panel risk-panel"><div className="panel-head"><div><p>RISK DISTRIBUTION</p><h2>Network Assets</h2></div></div><div className="risk-ring"><div className="ring-inner"><strong>{data.network_security_score}</strong><span>SECURITY</span></div></div><div className="risk-legend"><span><i className="low"/>Low <b>{data.risk_categories.LOW}</b></span><span><i className="medium"/>Medium <b>{data.risk_categories.MEDIUM}</b></span><span><i className="high"/>High <b>{data.risk_categories.HIGH}</b></span></div></article></section><section className="dashboard-grid bottom"><article className="panel"><div className="panel-head"><div><p>LIVE INVENTORY</p><h2>Virtual Network Assets</h2></div></div><div className="asset-list">{data.assets.map((a:any)=><div className="asset-row" key={a.id}><div className={`device-dot ${a.status==='WATCH'?'watch':''}`}><Network size={16}/></div><div><b>{a.name}</b><span>{a.id} · {a.type}</span></div><strong className={a.status==='WATCH'?'amber':'green'}>{a.status}</strong></div>)}</div></article><article className="panel"><div className="panel-head"><div><p>RECENT ACTIVITY</p><h2>Security Incidents</h2></div></div><div className="incident-list">{data.recent_incidents.length ? data.recent_incidents.map((i:any)=><div className="incident-row" key={i.id}><AlertTriangle size={16}/><div><b>{i.category}</b><span>{i.asset}</span></div><strong className="critical">{i.severity}</strong></div>) : <div className="empty">No incidents detected</div>}</div></article></section></>
}

function DigitalTwin() {
  const [assets, setAssets] = useState<any[]>([])
  const [assetsReady, setAssetsReady] = useState(false)
  const [scenario, setScenario] = useState('BRUTE_FORCE')
  const [target, setTarget] = useState('AST-003')
  const [intensity, setIntensity] = useState(70)
  const [result, setResult] = useState<any>(null)
  useEffect(()=>{api('/api/assets').then(d=>{setAssets(d.assets);setAssetsReady(true)}).catch(()=>setAssetsReady(true))},[])
  const run=async()=>{setResult(null);const d=await api('/api/simulations',{method:'POST',body:JSON.stringify({scenario,target_asset_id:target,intensity,duration:30,event_count:120,random_seed:42})});setResult(d)}
  return <><header className="page-header"><div><p className="eyebrow">DIGITAL ENVIRONMENT</p><h1>Virtual Network Twin</h1></div><button className="primary" onClick={run}><Play size={16}/> Run simulation</button></header><section className="twin-grid"><article className="panel topology"><div className="panel-head"><div><p>LIVE TOPOLOGY</p><h2>Corporate Network</h2></div><div className="topology-actions"><button className="icon-button"><Boxes size={16}/></button><button className="icon-button"><Network size={16}/></button></div></div><div className="canvas"><div className="network-line l1"/><div className="network-line l2"/><div className="network-line l3"/><div className="network-line l4"/> {assets.map((a,i)=>{const pos=[[18,45],[43,18],[43,72],[68,45],[86,18],[86,72]][i]||[50,50];return <button className={`network-node ${a.status==='WATCH'||result?'watch':''}`} style={{left:`${pos[0]}%`,top:`${pos[1]}%`}} key={a.asset_id} onClick={()=>setTarget(a.asset_id)}><Network size={20}/><b>{a.name}</b><span>{a.ip_address}</span></button>})}{!assetsReady&&<div className="loading">Loading topology...</div>}</div></article><aside className="panel controls"><div className="panel-head"><div><p>SCENARIO ENGINE</p><h2>Simulation Controls</h2></div></div><label>Threat scenario<select value={scenario} onChange={e=>setScenario(e.target.value)}><option>DDOS_LIKE</option><option>BRUTE_FORCE</option><option>PORT_SCAN</option><option>DATA_TRANSFER</option><option>MALWARE</option><option>INSIDER</option><option>UNAUTHORIZED_ACCESS</option></select></label><label>Target asset<select value={target} onChange={e=>setTarget(e.target.value)}>{assets.map(a=><option key={a.asset_id} value={a.asset_id}>{a.name}</option>)}</select></label><label>Intensity <b>{intensity}%</b><input type="range" min="1" max="100" value={intensity} onChange={e=>setIntensity(+e.target.value)}/></label>{result&&<div className="result-box"><span>SIMULATION COMPLETE</span><strong>{result.suspicious_events} suspicious events</strong><p>Seed {result.random_seed} · {result.event_count} synthetic events</p></div>}</aside></section></>
}

function Analytics() {
  const [metrics,setMetrics]=useState<any>(null)
  useEffect(()=>{api('/api/models/metrics').then(setMetrics)},[])
  return <><header className="page-header"><div><p className="eyebrow">RESEARCH & ANALYTICS</p><h1>Model Intelligence</h1></div><button className="primary" onClick={()=>window.print()}>Export report</button></header>{!metrics?<div className="loading">Evaluating model registry...</div>:<><section className="metric-grid"><Metric icon={BarChart3} label="Accuracy" value={metrics.metrics.accuracy}/><Metric icon={ShieldCheck} label="Precision" value={metrics.metrics.precision} tone="cyan"/><Metric icon={Activity} label="Recall" value={metrics.metrics.recall} tone="green"/><Metric icon={Sparkles} label="F1 Score" value={metrics.metrics.f1_score} tone="purple"/></section><section className="dashboard-grid"><article className="panel"><div className="panel-head"><div><p>MODEL PERFORMANCE</p><h2>Evaluation Metrics</h2></div></div><table className="data-table"><tbody><tr><td>Training rows</td><b>{metrics.metrics.training_rows}</b></tr><tr><td>Test rows</td><b>{metrics.metrics.test_rows}</b></tr><tr><td>ROC-AUC</td><b>{metrics.metrics.roc_auc}</b></tr><tr><td>False-positive rate</td><b>{metrics.metrics.false_positive_rate}</b></tr></tbody></table></article><article className="panel"><div className="panel-head"><div><p>FEATURE IMPORTANCE</p><h2>Random Forest Factors</h2></div></div><div className="feature-bars">{Object.entries(metrics.feature_importance).sort((a:any,b:any)=>b[1]-a[1]).slice(0,7).map(([name,value]:any)=><div key={name}><span>{name}</span><div><i style={{width:`${Math.max(3,+value*100)}%`}}/></div><b>{value}</b></div>)}</div></article></section></>}</>
}

function Incidents() {
  const [items,setItems]=useState<any[]>([])
  useEffect(()=>{api('/api/incidents').then(d=>setItems(d.incidents))},[])
  return <><header className="page-header"><div><p className="eyebrow">SOC WORKFLOW</p><h1>Incident Management</h1></div></header><article className="panel"><table className="incident-table"><thead><tr><th>Incident</th><th>Category</th><th>Asset</th><th>Severity</th><th>Status</th></tr></thead><tbody>{items.map(i=><tr key={i.id}><td>{i.incident_id}</td><td>{i.category}</td><td>{i.related_asset}</td><td><span className={`badge ${i.severity.toLowerCase()}`}>{i.severity}</span></td><td>{i.status}</td></tr>)}</tbody></table>{!items.length&&<div className="empty">No incidents recorded. Run a simulation to create a finding.</div>}</article></>
}

function RiskPage() {
  const [data, setData] = useState<any>(null)
  useEffect(() => { api('/api/risk/summary').then(setData) }, [])
  return <><header className="page-header"><div><p className="eyebrow">PREDICTIVE ASSESSMENT</p><h1>Asset Risk Analysis</h1></div></header>
    {!data ? <div className="loading">Calculating asset risk...</div> : <><section className="metric-grid"><Metric icon={Gauge} label="Network Average" value={data.network_average.toFixed(1)} tone="red"/><Metric icon={AlertTriangle} label="High / Critical Assets" value={data.assets.filter((a:any) => a.risk_category==='HIGH'||a.risk_category==='CRITICAL').length} tone="amber"/><Metric icon={ShieldCheck} label="Assets Assessed" value={data.assets.length} tone="green"/><Metric icon={Activity} label="Formula" value="Likelihood × Impact" tone="cyan"/></section>
    <article className="panel"><div className="panel-head"><div><p>RISK HEATMAP</p><h2>Asset Priorities</h2></div></div><div className="asset-list">{data.assets.map((a:any)=><div className="asset-row" key={a.asset_id}><div className="device-dot"><Gauge size={16}/></div><div><b>{a.name}</b><span>{a.asset_id}</span></div><strong className={a.risk_category==='LOW'?'green':a.risk_category==='MEDIUM'?'amber':'critical'}>{a.risk_category} · {a.risk_score}</strong></div>)}</div></article></>}</>
}

function Recommendations() {
  const [items, setItems] = useState<any[]>([])
  const load = () => api('/api/recommendations').then(d => setItems(d.recommendations))
  useEffect(() => { load() }, [])
  const update = async (id:number, status:string) => { await api(`/api/recommendations/${id}`, {method:'PUT',body:JSON.stringify({status})}); load() }
  return <><header className="page-header"><div><p className="eyebrow">DEFENSIVE RESPONSE</p><h1>Security Recommendations</h1></div></header>
    <section className="dashboard-grid">{items.map(r=><article className="panel" key={r.id}><div className="panel-head"><div><p>{r.priority} PRIORITY · {r.related_asset}</p><h2>{r.title}</h2></div><span className="badge high">{r.status}</span></div><div style={{padding:16}}><p style={{color:'#9aabc0',fontSize:12}}>{r.reason}</p><p style={{marginTop:12,fontSize:12}}><b>Action:</b> {r.action}</p><p style={{marginTop:8,fontSize:11,color:'#58d6a2'}}>{r.expected_benefit}</p><div style={{display:'flex',gap:8,marginTop:14}}><button className="primary" onClick={()=>update(r.id,'ACCEPTED')}>Accept</button><button className="status-button" onClick={()=>update(r.id,'COMPLETED')}>Complete</button></div></div></article>)}</section>{!items.length&&<div className="empty">No recommendations yet. Run a threat simulation to generate defensive actions.</div>}</>
}

function Experiments() {
  const [items,setItems]=useState<any[]>([])
  useEffect(()=>{api('/api/experiments').then(d=>setItems(d.experiments))},[])
  return <><header className="page-header"><div><p className="eyebrow">REPRODUCIBLE RESEARCH</p><h1>Experiment Registry</h1></div></header><article className="panel"><table className="incident-table"><thead><tr><th>Experiment</th><th>Random Seed</th><th>Model Version</th><th>Created</th></tr></thead><tbody>{items.map(e=><tr key={e.id}><td>{e.name}</td><td>{e.random_seed}</td><td>{e.model_version}</td><td>{new Date(e.created_at).toLocaleString()}</td></tr>)}</tbody></table>{!items.length&&<div className="empty">No experiments have been saved.</div>}</article></>
}

function GitHubPush() {
  const [status,setStatus]=useState<any>(null)
  const [deployment,setDeployment]=useState<DeploymentStatus|null>(null)
  const [remote,setRemote]=useState<RemoteVerification|null>(null)
  const [repository,setRepository]=useState('')
  const [message,setMessage]=useState('Project update')
  const [confirmed,setConfirmed]=useState(false)
  const [busy,setBusy]=useState(false)
  const [result,setResult]=useState('')
  const [error,setError]=useState('')
  const refresh=async()=>{setError('');try{const data=await api('/api/deployment/status');setDeployment(data);setStatus(data.github)}catch(e:any){setError(e.message)}}
  useEffect(()=>{refresh()},[])
  const run=async(action:string,options:RequestInit={})=>{
    setBusy(true);setError('');setResult('')
    try{const data=await api(action,options);setResult(JSON.stringify(data));await refresh();return data}catch(e:any){setError(e.message);return null}finally{setBusy(false)}
  }
  const initialize=()=>run('/api/git/init',{method:'POST'})
  const connect=()=>run('/api/git/connect',{method:'POST',body:JSON.stringify({repository_url:repository})})
  const pull=()=>run('/api/git/pull',{method:'POST'})
  const commit=()=>run('/api/git/commit',{method:'POST',body:JSON.stringify({message,confirmed})})
  const push=()=>run('/api/git/push',{method:'POST',body:JSON.stringify({confirmed})})
  const verify=async()=>{const data=await run('/api/git/verify');if(data)setRemote(data)}
  return <><header className="page-header"><div><p className="eyebrow">SOURCE CONTROL</p><h1>GitHub Repository Push</h1></div><button className="status-button" onClick={refresh} disabled={busy}><GitBranch size={14}/> REFRESH STATUS</button></header>
    <section className="dashboard-grid"><article className="panel"><div className="panel-head"><div><p>REPOSITORY CONNECTION</p><h2>GitHub Remote</h2></div><GitBranch size={18}/></div><div style={{padding:16}}><label>Repository URL<input value={repository} onChange={e=>setRepository(e.target.value)} placeholder="https://github.com/user/cyber-twin-ai.git"/></label><div style={{display:'flex',gap:8,marginTop:12}}><button className="primary" onClick={initialize} disabled={busy}>Initialize Git</button><button className="status-button" onClick={connect} disabled={busy||!repository}>Connect Repository</button></div></div></article>
    <article className="panel"><div className="panel-head"><div><p>WORKTREE STATUS</p><h2>{status?.branch ? `Branch: ${status.branch}` : 'Repository status'}</h2></div></div><div style={{padding:16}}><div className="risk-legend" style={{justifyContent:'flex-start',fontSize:12}}><span>Git: <b>{status?.git_installed?'Installed':'Unavailable'}</b></span><span>Initialized: <b>{status?.initialized?'Yes':'No'}</b></span><span>Changed: <b>{status?.changed_count||0}</b></span></div>{status?.secret_files?.length>0&&<div className="error" style={{marginTop:12}}>Secret/private files detected: {status.secret_files.join(', ')}</div>}</div></article></section>
    <section className="dashboard-grid"><article className="panel"><div className="panel-head"><div><p>GITHUB SYNCHRONIZATION</p><h2>Repository Status</h2></div></div><div style={{padding:16}}><div className="risk-legend" style={{justifyContent:'flex-start',fontSize:12}}><span>Repository: <b>{status?.repository_url||'Not connected'}</b></span><span>Branch: <b>{status?.branch||'Unknown'}</b></span><span>Latest commit: <b>{status?.latest_commit?.id?.slice(0,12)||'None'}</b></span></div><div style={{marginTop:12}}><button className="status-button" onClick={verify} disabled={busy||!status?.remotes?.length}>VERIFY REMOTE COMMIT</button></div>{remote&&<div className="success" style={{marginTop:12}}>Remote commit {remote.remote_commit?.slice(0,12)} · {remote.matches_local?'matches local':'does not match local'} · {remote.remote_commit_timestamp}</div>}</div></article>
    <article className="panel"><div className="panel-head"><div><p>RENDER DEPLOYMENT</p><h2>Production Status</h2></div></div><div style={{padding:16}}>{['frontend','backend'].map(name=>{const item=deployment?.render?.[name];return <div key={name} style={{marginBottom:14}}><b>{name.toUpperCase()}</b><div style={{fontSize:12,marginTop:5}}>Status: <b>{item?.status||'unknown'}</b></div>{item?.latest_deployed_commit&&<div style={{fontSize:12}}>Commit: {item.latest_deployed_commit.slice(0,12)}</div>}{item?.latest_deployment_timestamp&&<div style={{fontSize:12}}>Timestamp: {item.latest_deployment_timestamp}</div>}{item?.failure_message&&<div className="error" style={{marginTop:6}}>{item.failure_message}</div>}{item?.message&&<div style={{fontSize:12,color:'#9aabc0',marginTop:5}}>{item.message}</div>}</div>})}</div></article></section>
    <section className="dashboard-grid"><article className="panel"><div className="panel-head"><div><p>FILES READY TO UPLOAD</p><h2>Changed Files</h2></div></div><div className="asset-list">{status?.changed_files?.length?status.changed_files.map((f:any)=><div className="asset-row" key={f.path}><div className="device-dot"><GitBranch size={16}/></div><div><b>{f.path}</b><span>{f.status}</span></div></div>):<div className="empty">No changed files detected.</div>}</div></article>
    <article className="panel"><div className="panel-head"><div><p>CONFIRMED UPLOAD</p><h2>Commit and Push</h2></div></div><div style={{padding:16}}><label>Commit message<input value={message} onChange={e=>setMessage(e.target.value)}/></label><label style={{display:'flex',alignItems:'center',gap:8}}><input type="checkbox" checked={confirmed} onChange={e=>setConfirmed(e.target.checked)} style={{width:16,height:16,margin:0}}/> I confirm staging and pushing to the selected remote</label><div style={{display:'flex',gap:8,flexWrap:'wrap'}}><button className="status-button" onClick={pull} disabled={busy||!status?.initialized}>Pull Latest</button><button className="primary" onClick={commit} disabled={busy||!confirmed}>Commit Changes</button><button className="primary" onClick={push} disabled={busy||!confirmed||!status?.remotes?.length}>Push to GitHub</button></div></div></article></section>
    {error&&<div className="error">{error}</div>}{result&&<div className="success">{result}</div>}</>
}

function AppShell({ user, onLogout }: { user:any, onLogout:()=>void }) {
  const [collapsed,setCollapsed]=useState(false)
  const nav=[['','Command Center',LayoutDashboard],['twin','Digital Twin',Network],['simulation','Simulations',FlaskConical],['risk','Risk Assessment',Gauge],['incidents','Incidents',Siren],['recommendations','Recommendations',ShieldCheck],['experiments','Experiments',FlaskConical],['analytics','Research Centre',BarChart3],['github','GitHub Push',GitBranch],['assistant','AI Assistant',Bot],['reports','Reports',ShieldCheck],['settings','Settings',SlidersHorizontal]]
  return <div className={`app-shell ${collapsed?'collapsed':''}`}><aside className="sidebar"><button className="collapse" onClick={()=>setCollapsed(v=>!v)}><Menu size={19}/></button><div className="brand"><ShieldCheck size={28}/><div><b>CYBER TWIN</b><span>AI</span></div></div><nav>{nav.map(([path,label,Icon]:any)=><NavLink key={path} to={`/${path}`} end={path===''}><Icon size={18}/><span>{label}</span></NavLink>)}</nav><div className="sidebar-user"><CircleUserRound size={26}/><div><b>{user.name}</b><span>{user.role}</span></div><button onClick={onLogout}><LogOut size={16}/></button></div></aside><main className="main-content"><Routes><Route path="/" element={<Dashboard/>}/><Route path="/twin" element={<DigitalTwin/>}/><Route path="/simulation" element={<DigitalTwin/>}/><Route path="/risk" element={<RiskPage/>}/><Route path="/analytics" element={<Analytics/>}/><Route path="/incidents" element={<Incidents/>}/><Route path="/recommendations" element={<Recommendations/>}/><Route path="/experiments" element={<Experiments/>}/><Route path="/github" element={<GitHubPush/>}/><Route path="/assistant" element={<Assistant/>}/><Route path="/reports" element={<Reports/>}/><Route path="/settings" element={<Settings/>}/></Routes></main></div>
}

function Assistant() {
  const [question, setQuestion] = useState('Why is this asset at high risk?')
  const [answer, setAnswer] = useState('Ask a question to summarize the latest connected system state.')
  const ask = async () => {
    const data = await api('/api/risk/summary')
    const top = [...data.assets].sort((a: any, b: any) => b.risk_score - a.risk_score)[0]
    if (!top) {
      setAnswer('No risk records are available yet.')
      return
    }
    const priority = top.risk_category === 'HIGH' || top.risk_category === 'CRITICAL'
      ? 'Prioritize patching and access restrictions for this asset.'
      : 'Continue monitoring the asset.'
    setAnswer(`The highest-risk asset is ${top.name} (${top.asset_id}) with a calculated risk score of ${top.risk_score}. ${priority}`)
  }
  return <>
    <header className="page-header"><div><p className="eyebrow">LOCAL KNOWLEDGE ASSISTANT</p><h1>AI Cybersecurity Assistant</h1></div></header>
    <section className="assistant-layout">
      <article className="panel chat"><div className="chat-answer"><Bot size={20}/><p>{answer}</p></div>
        <div className="chat-input"><input value={question} onChange={e => setQuestion(e.target.value)} onKeyDown={e => { if (e.key === 'Enter') ask() }}/><button onClick={ask}>Send</button></div>
      </article>
      <article className="panel"><div className="panel-head"><h2>Suggested questions</h2></div>
        {['Why is this asset at high risk?','Which asset should be secured first?','Summarize the latest simulation','How can network risk be reduced?'].map(q => <button className="suggestion" key={q} onClick={() => setQuestion(q)}>{q}</button>)}
      </article>
    </section>
  </>
}

function Reports(){const [status,setStatus]=useState('')
const generate=async()=>{const d=await api('/api/reports',{method:'POST',body:JSON.stringify({title:'CYBER TWIN AI Security Assessment'})});setStatus(`${d.id} generated successfully`)}
return <><header className="page-header"><div><p className="eyebrow">ASSESSMENT OUTPUT</p><h1>Security Reports</h1></div><button className="primary" onClick={generate}>Generate report</button></header><article className="panel"><div className="report-list"><div><ShieldCheck size={24}/><div><b>Network Security Assessment</b><span>Assets, simulations, detections and recommendations</span></div><strong>AVAILABLE</strong></div></div>{status&&<div className="success">{status}</div>}</article></>}

function Settings(){return <><header className="page-header"><div><p className="eyebrow">PLATFORM</p><h1>Settings & Access</h1></div></header><section className="dashboard-grid"><article className="panel"><div className="panel-head"><h2>Current configuration</h2></div><label>API endpoint<input value={API} readOnly/></label><label>Database<input value="SQLite (local development)" readOnly/></label></article><article className="panel"><div className="panel-head"><h2>Roles</h2></div><div className="role-row"><b>Administrator</b><span>Full platform management</span></div><div className="role-row"><b>Security Analyst</b><span>Monitoring and incident investigation</span></div><div className="role-row"><b>Researcher</b><span>Experiments and model analytics</span></div></article></section></>}

export default function App() {
  const [user,setUser]=useState<any>(()=>{
    if (!localStorage.getItem('cyber_token')) return null
    const value=localStorage.getItem('cyber_user')
    try { return value?JSON.parse(value):null } catch { return null }
  })
  useEffect(()=>{
    const handleExpired=()=>setUser(null)
    window.addEventListener('cyber-auth-expired',handleExpired)
    return ()=>window.removeEventListener('cyber-auth-expired',handleExpired)
  },[])
  const login=(u:any)=>{localStorage.setItem('cyber_user',JSON.stringify(u));setUser(u)}
  const logout=()=>{localStorage.removeItem('cyber_token');localStorage.removeItem('cyber_user');setUser(null)}
  return <BrowserRouter><Routes>{user?<Route path="/*" element={<AppShell user={user} onLogout={logout}/>}/>:<Route path="/*" element={<Login onLogin={login}/>}/>}</Routes></BrowserRouter>
}
