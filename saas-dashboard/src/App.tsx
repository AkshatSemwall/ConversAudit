import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  BarChart3, Users, MessageSquare, Brain, Target, 
  Lightbulb, FileText, Settings, Search, Bell, 
  Menu, X, TrendingUp, TrendingDown, Activity, User, MessageCircle
} from 'lucide-react';
import { 
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, BarChart, Bar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar
} from 'recharts';

import { 
  kpis, trendData, sentimentData, agentLeaderboard, 
  conversations, chatReplay, coachingRadarData, failureHeatmap, 
  nlpEntities, aiChatMock 
} from './data/mockData';
import { cn } from './lib/utils';

// --- UI Components ---
const Card = ({ children, className }: { children: React.ReactNode, className?: string }) => (
  <div className={cn("bg-white dark:bg-[#111116] border border-gray-200 dark:border-gray-800 rounded-xl shadow-sm", className)}>
    {children}
  </div>
);

// --- Layout Component ---
function Layout({ children, activeTab, setActiveTab }: any) {
  const [isSidebarOpen, setSidebarOpen] = useState(true);
  const [isDark, setIsDark] = useState(true);

  React.useEffect(() => {
    if (isDark) document.documentElement.classList.add('dark');
    else document.documentElement.classList.remove('dark');
  }, [isDark]);

  const navItems = [
    { id: 'dashboard', label: 'Executive Dashboard', icon: BarChart3 },
    { id: 'analytics', label: 'Agent Analytics', icon: Users },
    { id: 'explorer', label: 'Conversation Explorer', icon: MessageSquare },
    { id: 'coaching', label: 'AI Coaching Center', icon: Target },
    { id: 'failures', label: 'Failure Patterns', icon: Activity },
    { id: 'nlp', label: 'NLP Intelligence', icon: Lightbulb },
    { id: 'aicoach', label: 'AI Sales Coach', icon: Brain },
    { id: 'reports', label: 'Reports & Exports', icon: FileText },
  ];

  return (
    <div className="flex h-screen bg-gray-50 dark:bg-[#0a0a0f] text-gray-900 dark:text-gray-100 overflow-hidden font-sans">
      
      {/* Sidebar */}
      <motion.aside 
        initial={{ width: 280 }}
        animate={{ width: isSidebarOpen ? 280 : 80 }}
        className="flex-shrink-0 bg-white dark:bg-[#13131a] border-r border-gray-200 dark:border-gray-800 flex flex-col transition-all duration-300 z-20"
      >
        <div className="h-16 flex items-center justify-between px-4 border-b border-gray-200 dark:border-gray-800">
          {isSidebarOpen && (
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded-lg bg-indigo-600 flex items-center justify-center text-white font-bold">C</div>
              <span className="font-bold text-lg tracking-tight">ConversAudit</span>
            </div>
          )}
          <button onClick={() => setSidebarOpen(!isSidebarOpen)} className="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg">
            <Menu size={20} />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto py-4 px-3 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={cn(
                  "w-full flex items-center gap-3 px-3 py-2.5 rounded-lg transition-all",
                  isActive 
                    ? "bg-indigo-50 dark:bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 font-medium" 
                    : "hover:bg-gray-100 dark:hover:bg-gray-800/50 text-gray-600 dark:text-gray-400"
                )}
              >
                <Icon size={20} className={isActive ? "text-indigo-600 dark:text-indigo-400" : ""} />
                {isSidebarOpen && <span>{item.label}</span>}
              </button>
            );
          })}
        </nav>
      </motion.aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col h-screen overflow-hidden">
        {/* Topbar */}
        <header className="h-16 bg-white/80 dark:bg-[#0a0a0f]/80 backdrop-blur-md border-b border-gray-200 dark:border-gray-800 flex items-center justify-between px-6 z-10">
          <div className="flex items-center gap-4 bg-gray-100 dark:bg-gray-800/50 px-3 py-1.5 rounded-lg w-96 border border-gray-200 dark:border-gray-700 focus-within:border-indigo-500 transition-colors">
            <Search size={18} className="text-gray-400" />
            <input 
              type="text" 
              placeholder="Search conversations, agents, or insights..." 
              className="bg-transparent border-none outline-none text-sm w-full"
            />
          </div>
          <div className="flex items-center gap-4">
            <button onClick={() => setIsDark(!isDark)} className="p-2 rounded-full hover:bg-gray-100 dark:hover:bg-gray-800">
              {isDark ? <Lightbulb size={18} /> : <Settings size={18} />}
            </button>
            <button className="p-2 rounded-full hover:bg-gray-100 dark:hover:bg-gray-800 relative">
              <Bell size={18} />
              <span className="absolute top-1 right-1 w-2 h-2 bg-red-500 rounded-full"></span>
            </button>
            <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-indigo-500 to-purple-500 flex items-center justify-center text-white text-sm font-bold shadow-md cursor-pointer">
              AS
            </div>
          </div>
        </header>

        {/* Page Content */}
        <main className="flex-1 overflow-y-auto p-6 relative">
          <AnimatePresence mode="wait">
            <motion.div
              key={activeTab}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
              transition={{ duration: 0.2 }}
              className="h-full"
            >
              {children}
            </motion.div>
          </AnimatePresence>
        </main>
      </div>
    </div>
  );
}

// --- Tab Views ---

function DashboardView() {
  return (
    <div className="space-y-6">
      <div className="flex justify-between items-end">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Executive Overview</h1>
          <p className="text-gray-500 dark:text-gray-400">High-level sales intelligence metrics for the last 30 days.</p>
        </div>
        <button className="bg-indigo-600 hover:bg-indigo-700 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors shadow-lg shadow-indigo-500/20">
          Generate Full Report
        </button>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {Object.entries(kpis).map(([key, data]) => (
          <Card key={key} className="p-5 flex flex-col justify-between group hover:border-indigo-500/50 transition-colors">
            <div className="flex justify-between items-start mb-4">
              <span className="text-sm font-medium text-gray-500 dark:text-gray-400 capitalize">
                {key.replace(/([A-Z])/g, ' $1').trim()}
              </span>
              <div className={cn("px-2 py-1 rounded-md text-xs font-semibold flex items-center gap-1", 
                data.trend === 'up' ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-500/10 dark:text-emerald-400" : 
                data.trend === 'down' ? "bg-rose-100 text-rose-700 dark:bg-rose-500/10 dark:text-rose-400" :
                "bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-400"
              )}>
                {data.trend === 'up' ? <TrendingUp size={12} /> : data.trend === 'down' ? <TrendingDown size={12} /> : null}
                {data.change}
              </div>
            </div>
            <div className="text-3xl font-bold tracking-tight">{data.value}</div>
          </Card>
        ))}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="p-6 col-span-2">
          <h3 className="text-lg font-semibold mb-6">Audit Score & Volume Trend</h3>
          <div className="h-[300px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={trendData}>
                <defs>
                  <linearGradient id="colorScore" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#6366f1" stopOpacity={0.3}/>
                    <stop offset="95%" stopColor="#6366f1" stopOpacity={0}/>
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="currentColor" className="opacity-10" />
                <XAxis dataKey="date" stroke="currentColor" className="text-xs opacity-50" tickLine={false} axisLine={false} />
                <YAxis stroke="currentColor" className="text-xs opacity-50" tickLine={false} axisLine={false} />
                <Tooltip contentStyle={{ backgroundColor: '#111116', border: '1px solid #333', borderRadius: '8px' }} />
                <Area type="monotone" dataKey="score" stroke="#6366f1" strokeWidth={3} fillOpacity={1} fill="url(#colorScore)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-6">
          <h3 className="text-lg font-semibold mb-6">Sentiment Distribution</h3>
          <div className="h-[300px] w-full flex items-center justify-center relative">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={sentimentData} cx="50%" cy="50%" innerRadius={70} outerRadius={100} paddingAngle={5} dataKey="value" stroke="none">
                  {sentimentData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ backgroundColor: '#111116', border: '1px solid #333', borderRadius: '8px' }} />
              </PieChart>
            </ResponsiveContainer>
            <div className="absolute inset-0 flex items-center justify-center flex-col pointer-events-none">
              <span className="text-3xl font-bold">65%</span>
              <span className="text-sm text-emerald-500 font-medium">Positive</span>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
}

function ExplorerView() {
  const [selectedConv, setSelectedConv] = useState<any>(null);

  return (
    <div className="h-full flex gap-6 overflow-hidden">
      {/* Table */}
      <Card className="flex-1 flex flex-col overflow-hidden">
        <div className="p-4 border-b border-gray-200 dark:border-gray-800">
          <h3 className="text-lg font-semibold">Conversations</h3>
        </div>
        <div className="flex-1 overflow-auto p-0">
          <table className="w-full text-left text-sm">
            <thead className="bg-gray-50 dark:bg-gray-800/50 text-gray-500 dark:text-gray-400 sticky top-0">
              <tr>
                <th className="p-4 font-medium">ID</th>
                <th className="p-4 font-medium">Customer</th>
                <th className="p-4 font-medium">Agent</th>
                <th className="p-4 font-medium">Score</th>
                <th className="p-4 font-medium">Sentiment</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-200 dark:divide-gray-800">
              {conversations.map((c) => (
                <tr 
                  key={c.id} 
                  onClick={() => setSelectedConv(c)}
                  className={cn(
                    "hover:bg-gray-50 dark:hover:bg-gray-800/30 cursor-pointer transition-colors",
                    selectedConv?.id === c.id ? "bg-indigo-50 dark:bg-indigo-500/10" : ""
                  )}
                >
                  <td className="p-4 font-medium">{c.id}</td>
                  <td className="p-4">{c.customer}</td>
                  <td className="p-4 flex items-center gap-2">
                    <User size={14} className="opacity-50"/> {c.agent}
                  </td>
                  <td className="p-4">
                    <span className={cn(
                      "font-semibold", 
                      c.score >= 90 ? "text-emerald-500" : c.score < 70 ? "text-rose-500" : "text-amber-500"
                    )}>{c.score}</span>
                  </td>
                  <td className="p-4">
                    <span className={cn(
                      "px-2 py-1 rounded-full text-xs font-medium",
                      c.sentiment === 'Positive' ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-500/10 dark:text-emerald-400" :
                      c.sentiment === 'Negative' ? "bg-rose-100 text-rose-700 dark:bg-rose-500/10 dark:text-rose-400" :
                      "bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-400"
                    )}>{c.sentiment}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Side Panel */}
      <AnimatePresence>
        {selectedConv && (
          <motion.div 
            initial={{ width: 0, opacity: 0 }}
            animate={{ width: 450, opacity: 1 }}
            exit={{ width: 0, opacity: 0 }}
            className="flex-shrink-0"
          >
            <Card className="h-full flex flex-col border-indigo-200 dark:border-indigo-900 shadow-xl overflow-hidden">
              <div className="p-4 border-b border-gray-200 dark:border-gray-800 flex justify-between items-center bg-gray-50 dark:bg-gray-800/30">
                <div>
                  <h3 className="font-semibold text-lg">{selectedConv.id} Replay</h3>
                  <p className="text-xs text-gray-500">{selectedConv.customer} &bull; {selectedConv.date}</p>
                </div>
                <button onClick={() => setSelectedConv(null)} className="p-1.5 hover:bg-gray-200 dark:hover:bg-gray-700 rounded-lg">
                  <X size={18} />
                </button>
              </div>
              <div className="flex-1 overflow-y-auto p-4 space-y-4 bg-gray-50/50 dark:bg-[#0a0a0f]/50">
                {chatReplay.map(msg => (
                  <div key={msg.id} className={cn("flex flex-col max-w-[85%]", msg.role === 'agent' ? "ml-auto items-end" : "mr-auto items-start")}>
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-xs font-medium text-gray-500">{msg.sender}</span>
                      <span className="text-[10px] text-gray-400">{msg.time}</span>
                    </div>
                    <div className={cn(
                      "px-4 py-2.5 rounded-2xl text-sm shadow-sm",
                      msg.role === 'agent' 
                        ? "bg-indigo-600 text-white rounded-tr-sm" 
                        : "bg-white dark:bg-[#1a1a24] border border-gray-200 dark:border-gray-800 rounded-tl-sm"
                    )}>
                      {msg.text}
                    </div>
                  </div>
                ))}
              </div>
            </Card>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

function CoachingView() {
  return (
    <div className="space-y-6">
      <div className="flex justify-between items-end">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">AI Coaching Center</h1>
          <p className="text-gray-500 dark:text-gray-400">Personalized feedback and skill gap analysis.</p>
        </div>
        <button className="bg-gradient-to-r from-purple-600 to-indigo-600 hover:opacity-90 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors shadow-lg shadow-purple-500/20 flex items-center gap-2">
          <Brain size={16} />
          Generate Action Plan
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="p-6">
          <h3 className="text-lg font-semibold mb-6">Team Skill Radar</h3>
          <div className="h-[300px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart cx="50%" cy="50%" outerRadius="70%" data={coachingRadarData}>
                <PolarGrid stroke="currentColor" className="opacity-20" />
                <PolarAngleAxis dataKey="subject" tick={{ fill: 'currentColor', opacity: 0.7, fontSize: 12 }} />
                <PolarRadiusAxis angle={30} domain={[0, 100]} tick={false} axisLine={false} />
                <Radar name="Score" dataKey="A" stroke="#8b5cf6" fill="#8b5cf6" fillOpacity={0.4} />
                <Tooltip contentStyle={{ backgroundColor: '#111116', border: '1px solid #333', borderRadius: '8px' }} />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <div className="col-span-2 space-y-4">
          <Card className="p-6 border-l-4 border-l-emerald-500">
            <h3 className="text-lg font-semibold text-emerald-600 dark:text-emerald-400 mb-2">Key Strengths</h3>
            <ul className="space-y-2 text-sm">
              <li className="flex items-start gap-2"><div className="w-1.5 h-1.5 rounded-full bg-emerald-500 mt-1.5"></div> Exceptional tone and empathy maintained in 95% of calls.</li>
              <li className="flex items-start gap-2"><div className="w-1.5 h-1.5 rounded-full bg-emerald-500 mt-1.5"></div> High adherence to the greeting and discovery protocols.</li>
            </ul>
          </Card>
          
          <Card className="p-6 border-l-4 border-l-rose-500">
            <h3 className="text-lg font-semibold text-rose-600 dark:text-rose-400 mb-2">Areas for Improvement</h3>
            <ul className="space-y-2 text-sm">
              <li className="flex items-start gap-2"><div className="w-1.5 h-1.5 rounded-full bg-rose-500 mt-1.5"></div> Objection handling regarding "Price" drops success rate by 40%.</li>
              <li className="flex items-start gap-2"><div className="w-1.5 h-1.5 rounded-full bg-rose-500 mt-1.5"></div> 60% of failed calls lacked a definitive closure attempt.</li>
            </ul>
          </Card>

          <Card className="p-6 bg-gradient-to-br from-indigo-50 to-purple-50 dark:from-indigo-950/30 dark:to-purple-950/30 border-indigo-100 dark:border-indigo-900">
            <div className="flex items-center gap-2 mb-3 text-indigo-700 dark:text-indigo-400 font-semibold">
              <Brain size={20} /> AI Recommendation
            </div>
            <p className="text-sm leading-relaxed dark:text-gray-300">
              Implement a targeted training session focused exclusively on the "Value Sandwich" technique to handle pricing objections. Agents should roleplay scenarios where they articulate 3 core benefits immediately before and after stating the price.
            </p>
          </Card>
        </div>
      </div>
    </div>
  );
}

function AICoachView() {
  return (
    <div className="h-full flex flex-col">
      <div className="mb-6">
        <h1 className="text-2xl font-bold tracking-tight">AI Sales Coach</h1>
        <p className="text-gray-500 dark:text-gray-400">Ask natural language questions about your team's performance.</p>
      </div>

      <Card className="flex-1 flex flex-col overflow-hidden bg-[#fafafa] dark:bg-[#0c0c11]">
        <div className="flex-1 p-6 overflow-y-auto space-y-6">
          {aiChatMock.map((msg, i) => (
            <div key={i} className={cn("flex gap-4 max-w-3xl", msg.sender === 'user' ? "ml-auto" : "")}>
              {msg.sender === 'ai' && (
                <div className="w-8 h-8 rounded-full bg-gradient-to-br from-indigo-500 to-purple-500 flex-shrink-0 flex items-center justify-center text-white shadow-lg">
                  <Brain size={16} />
                </div>
              )}
              <div className={cn(
                "p-4 rounded-2xl text-sm leading-relaxed shadow-sm",
                msg.sender === 'user' 
                  ? "bg-white dark:bg-[#1a1a24] border border-gray-200 dark:border-gray-800" 
                  : "bg-indigo-50 dark:bg-indigo-500/10 border border-indigo-100 dark:border-indigo-500/20 text-indigo-900 dark:text-indigo-100"
              )}>
                {msg.text}
              </div>
            </div>
          ))}
        </div>
        <div className="p-4 bg-white dark:bg-[#13131a] border-t border-gray-200 dark:border-gray-800">
          <div className="relative max-w-4xl mx-auto">
            <input 
              type="text" 
              placeholder="Ask about agent performance, missed objections, or coaching plans..."
              className="w-full bg-gray-100 dark:bg-[#0a0a0f] border border-gray-200 dark:border-gray-800 rounded-xl py-3 pl-4 pr-12 outline-none focus:border-indigo-500 transition-colors shadow-inner"
            />
            <button className="absolute right-2 top-2 p-1.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg shadow-md transition-colors">
              <MessageCircle size={18} />
            </button>
          </div>
        </div>
      </Card>
    </div>
  );
}

// --- App Container ---
export default function App() {
  const [activeTab, setActiveTab] = useState('dashboard');

  const renderContent = () => {
    switch (activeTab) {
      case 'dashboard': return <DashboardView />;
      case 'explorer': return <ExplorerView />;
      case 'coaching': return <CoachingView />;
      case 'aicoach': return <AICoachView />;
      default: return (
        <div className="flex flex-col items-center justify-center h-full text-gray-500">
          <Activity size={48} className="mb-4 opacity-20" />
          <h2 className="text-xl font-medium mb-2">Module In Development</h2>
          <p>This enterprise module is currently being finalized.</p>
        </div>
      );
    }
  };

  return (
    <Layout activeTab={activeTab} setActiveTab={setActiveTab}>
      {renderContent()}
    </Layout>
  );
}
