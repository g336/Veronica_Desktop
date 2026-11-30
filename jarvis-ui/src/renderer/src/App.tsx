import { useState, useEffect } from 'react'
import logoImg from './assets/logo.png'

type Message = { sender: string; text: string }
type DashboardData = { 
  weather: string
  news: string[]
  is_listening: boolean
  has_new_voice: boolean
  voice_input: string
  voice_response: string
}

function App() {
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [currentTime, setCurrentTime] = useState(new Date())
  const [isListening, setIsListening] = useState(false)
  const [chatLog, setChatLog] = useState<Message[]>([
    { sender: 'Veronica', text: 'System online. All subroutines nominal.' }
  ])
  
  const [dashboard, setDashboard] = useState<DashboardData>({
    weather: 'Syncing...',
    news: [],
    is_listening: false,
    has_new_voice: false,
    voice_input: '',
    voice_response: ''
  })

  // Live clock
  useEffect(() => {
    const timer = setInterval(() => setCurrentTime(new Date()), 1000)
    return () => clearInterval(timer)
  }, [])

  // Poll backend every 1s for news, weather, voice activity, and listening state
  useEffect(() => {
    const pollDashboard = async () => {
      try {
        const res = await fetch('http://127.0.0.1:8000/dashboard')
        const data: DashboardData = await res.json()
        setDashboard(data)
        setIsListening(data.is_listening)

        // Append voice commands automatically when detected
        if (data.has_new_voice && data.voice_input) {
          setChatLog(prev => [
            ...prev,
            { sender: 'You (Voice)', text: data.voice_input },
            { sender: 'Veronica', text: data.voice_response }
          ])
          // Clear voice flag in backend
          await fetch('http://127.0.0.1:8000/clear_voice', { method: 'POST' })
        }
      } catch (error) {
        console.error("Dashboard poll failed")
      }
    }

    pollDashboard()
    const interval = setInterval(pollDashboard, 1000)
    return () => clearInterval(interval)
  }, [])

  const sendCommand = async () => {
    if (!input.trim() || loading) return
    
    const userMessage = input
    const newChat = [...chatLog, { sender: 'You', text: userMessage }]
    setChatLog(newChat)
    setInput('')
    setLoading(true)

    try {
      const response = await fetch('http://127.0.0.1:8000/command', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ command: userMessage })
      })
      
      const data = await response.json()
      setChatLog([...newChat, { sender: data.sender, text: data.text }])
    } catch (error) {
      setChatLog([...newChat, { sender: 'System', text: 'Error: Connection offline.' }])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="h-screen w-full flex bg-[radial-gradient(ellipse_at_top_right,_var(--tw-gradient-stops))] from-slate-900 via-[#050914] to-black text-white font-sans overflow-hidden selection:bg-[#1C55D4]/30">
      
      {/* LEFT PANEL */}
      <div className="flex-1 flex flex-col justify-between p-10 border-r border-white/5 relative">
        
        {/* Ambient background glow matching your blue theme */}
        <div className="absolute top-0 left-0 w-full h-96 bg-[#1C55D4]/10 blur-[120px] pointer-events-none" />

        {/* Top Left: Logo updated to Veronica & Custom Blue/Yellow Glow */}
        <div className="flex items-center gap-6 relative z-10">
          <div 
            className={`w-20 h-20 rounded-full border-2 flex items-center justify-center transition-all duration-700 ${
              isListening 
                ? 'border-[#EDEE12] bg-[#1C55D4]/30 shadow-[0_0_50px_rgba(237,238,18,0.6)] scale-105 animate-pulse' 
                : 'border-[#1C55D4]/50 bg-[#1C55D4]/10 shadow-[0_0_20px_rgba(28,85,212,0.3)] hover:border-[#EDEE12]/50 hover:shadow-[0_0_30px_rgba(237,238,18,0.3)]'
            }`}
          >
            <div 
            className={`w-20 h-20 rounded-full border-2 overflow-hidden flex items-center justify-center transition-all duration-700 p-2 ${
              isListening 
                ? 'border-[#EDEE12] bg-[#1C55D4]/30 shadow-[0_0_50px_rgba(237,238,18,0.6)] scale-105 animate-pulse' 
                : 'border-[#1C55D4]/50 bg-[#1C55D4]/10 shadow-[0_0_20px_rgba(28,85,212,0.3)] hover:border-[#EDEE12]/50 hover:shadow-[0_0_30px_rgba(237,238,18,0.3)]'
            }`}
          >
            <img src={logoImg} alt="Veronica Logo" className="w-full h-full object-contain rounded-full" />
          </div>
          
          </div>
          {isListening && (
            <div className="flex flex-col">
              <span className="text-[#EDEE12] text-xs font-bold uppercase tracking-widest animate-pulse">
                Audio Link Active
              </span>
              <span className="text-slate-400 text-[10px] tracking-wider uppercase mt-1">
                Awaiting input...
              </span>
            </div>
          )}
        </div>

        {/* Flexible Spacer */}
        <div className="flex-1" />

        {/* Bottom Left: Chat Container */}
        <div className="w-full max-w-3xl flex flex-col justify-end relative z-10">
          
          {/* Scrollable Messages Area */}
          <div className="max-h-[55vh] overflow-y-auto mb-8 pr-6 space-y-6 [&::-webkit-scrollbar]:w-1.5 [&::-webkit-scrollbar-thumb]:bg-[#1C55D4] [&::-webkit-scrollbar-thumb]:rounded-full [&::-webkit-scrollbar-track]:bg-transparent">
            {chatLog.map((msg, index) => (
              <div key={index} className="flex flex-col space-y-2">
                <span className={`text-[10px] uppercase tracking-widest font-black flex items-center gap-2 ${
                  msg.sender === 'Veronica' || msg.sender === 'Jarvis'
                    ? 'text-[#EDEE12]' 
                    : msg.sender.includes('You') 
                    ? 'text-emerald-400' 
                    : 'text-rose-500'
                }`}>
                  {(msg.sender === 'Veronica' || msg.sender === 'Jarvis') && <div className="w-1.5 h-1.5 rounded-full bg-[#EDEE12] animate-pulse" />}
                  {msg.sender === 'Jarvis' ? 'Veronica' : msg.sender}
                </span>
                
                {/* Cinematic Chat Bubbles with Blue & Yellow highlights */}
                <span className={`text-sm leading-relaxed p-4 rounded-xl border inline-block backdrop-blur-md shadow-lg transition-all ${
                  msg.sender === 'Veronica' || msg.sender === 'Jarvis'
                    ? 'bg-[#1C55D4]/15 border-[#1C55D4]/40 text-blue-50 shadow-[#1C55D4]/10'
                    : 'bg-slate-800/40 border-slate-700/50 text-slate-200'
                }`}>
                  {msg.text}
                </span>
              </div>
            ))}
            
            {loading && (
              <div className="flex items-center gap-3 text-[#EDEE12] text-sm font-medium tracking-wide animate-pulse p-2">
                <div className="w-4 h-4 border-2 border-[#1C55D4] border-t-[#EDEE12] rounded-full animate-spin" />
                Querying intelligence networks...
              </div>
            )}
          </div>

          {/* Upgraded Input Field */}
          <div className="pt-2 relative">
            <input 
              value={input}
              disabled={loading}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && sendCommand()}
              className="w-full bg-slate-900/60 backdrop-blur-md border border-[#1C55D4]/60 rounded-xl px-6 py-5 text-white text-sm outline-none focus:border-[#EDEE12] focus:ring-4 focus:ring-[#1C55D4]/20 transition-all disabled:opacity-50 placeholder:text-slate-500 shadow-[inset_0_2px_15px_rgba(0,0,0,0.5)] tracking-wide"
              placeholder="Enter command directive for Veronica..."
            />
          </div>
        </div>

      </div>

      {/* RIGHT PANEL: Live Dashboard */}
      <div className="w-[420px] bg-slate-950/50 backdrop-blur-2xl border-l border-white/5 p-8 flex flex-col gap-8 shadow-2xl z-25">
        
        {/* Time Widget */}
        <div className="mt-4">
          <h2 className="text-slate-500 text-[10px] uppercase tracking-[0.3em] mb-3 font-bold flex items-center gap-2">
            <div className="w-1 h-1 bg-[#1C55D4] rounded-full" />
            Local Time
          </h2>
          <div className="text-6xl font-black text-transparent bg-clip-text bg-gradient-to-br from-white to-slate-400 tracking-tighter drop-shadow-sm">
            {currentTime.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
          </div>
          <div className="text-[#EDEE12] font-medium mt-2 tracking-wide text-sm">
            {currentTime.toLocaleDateString([], { weekday: 'long', month: 'long', day: 'numeric' })}
          </div>
        </div>

        {/* Location & Weather Widget */}
        <div className="p-6 rounded-2xl border border-[#1C55D4]/30 bg-gradient-to-br from-[#1C55D4]/10 to-transparent shadow-lg hover:border-[#EDEE12]/40 transition-colors">
          <h2 className="text-slate-500 text-[10px] uppercase tracking-[0.3em] mb-4 font-bold">Atmospheric Data</h2>
          <div className="flex justify-between items-center mb-3">
            <span className="text-slate-400 text-sm tracking-wide">Location</span>
            <span className="text-white font-semibold text-sm">Valsad, GJ</span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-slate-400 text-sm tracking-wide">Status</span>
            <span className="text-[#EDEE12] font-bold text-sm drop-shadow-[0_0_8px_rgba(237,238,18,0.4)]">{dashboard.weather}</span> 
          </div>
        </div>

        {/* Live News Feed Widget */}
        <div className="flex-1 flex flex-col min-h-0">
          <h2 className="text-slate-500 text-[10px] uppercase tracking-[0.3em] mb-4 font-bold flex items-center gap-2">
            <div className="w-2 h-2 bg-[#EDEE12] rounded-full animate-pulse" />
            Live Intelligence
          </h2>
          <div className="flex-1 rounded-2xl border border-white/5 bg-gradient-to-br from-white/[0.03] to-transparent p-6 overflow-y-auto [&::-webkit-scrollbar]:w-1 [&::-webkit-scrollbar-thumb]:bg-[#1C55D4] [&::-webkit-scrollbar-track]:bg-transparent shadow-lg">
            {dashboard.news && dashboard.news.length > 0 ? (
              <ul className="space-y-5">
                {dashboard.news.map((item, idx) => (
                  <li key={idx} className="text-slate-300 text-[13px] leading-relaxed border-b border-white/5 pb-5 last:border-0 hover:text-white transition-colors">
                    <span className="text-[#EDEE12] mr-2 opacity-80 font-bold">///</span> {item}
                  </li>
                ))}
              </ul>
            ) : (
              <div className="h-full flex items-center justify-center">
                <p className="text-slate-500 text-xs tracking-widest uppercase animate-pulse">Syncing RSS feeds...</p>
              </div>
            )}
          </div>
        </div>

      </div>
    </div>
  )
}

export default App