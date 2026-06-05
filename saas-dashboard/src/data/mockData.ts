import { format, subDays } from 'date-fns';

// 1. Executive Dashboard KPIs
export const kpis = {
  totalAudited: { value: 12450, change: "+12.5%", trend: "up" },
  avgScore: { value: 87.4, change: "+2.1%", trend: "up" },
  highRisk: { value: 142, change: "-5.4%", trend: "down" },
  csat: { value: 4.8, change: "+0.2%", trend: "up" },
  conversionReadiness: { value: 76, change: "+4.5%", trend: "up" },
  activeAgents: { value: 345, change: "0%", trend: "neutral" },
};

// 2. Trend Data (Last 30 Days)
export const trendData = Array.from({ length: 30 }).map((_, i) => ({
  date: format(subDays(new Date(), 29 - i), 'MMM dd'),
  score: 75 + Math.random() * 20,
  volume: 300 + Math.floor(Math.random() * 200),
}));

// 3. Sentiment Distribution
export const sentimentData = [
  { name: 'Positive', value: 65, color: '#10b981' },
  { name: 'Neutral', value: 25, color: '#6366f1' },
  { name: 'Negative', value: 10, color: '#ef4444' },
];

// 4. Agent Leaderboard
export const agentLeaderboard = [
  { id: 1, name: "Sarah Jenkins", score: 96, rank: 1, convos: 432, sentiment: "Excellent", closing: 88 },
  { id: 2, name: "Michael Chen", score: 94, rank: 2, convos: 389, sentiment: "Excellent", closing: 85 },
  { id: 3, name: "David Rodriguez", score: 91, rank: 3, convos: 410, sentiment: "Good", closing: 79 },
  { id: 4, name: "Emily Watson", score: 88, rank: 4, convos: 312, sentiment: "Good", closing: 74 },
  { id: 5, name: "James Wilson", score: 85, rank: 5, convos: 290, sentiment: "Neutral", closing: 68 },
  { id: 6, name: "Anita Kumar", score: 82, rank: 6, convos: 405, sentiment: "Neutral", closing: 65 },
  { id: 7, name: "Robert Taylor", score: 76, rank: 7, convos: 215, sentiment: "Needs Improvement", closing: 52 },
];

// 5. Conversations
export const conversations = [
  { id: "CONV-9081", customer: "Acme Corp", agent: "Sarah Jenkins", score: 98, sentiment: "Positive", date: "2026-06-05" },
  { id: "CONV-9082", customer: "TechFlow Inc", agent: "James Wilson", score: 65, sentiment: "Negative", date: "2026-06-05" },
  { id: "CONV-9083", customer: "Global Logistics", agent: "Michael Chen", score: 92, sentiment: "Positive", date: "2026-06-04" },
  { id: "CONV-9084", customer: "Peak Solutions", agent: "Robert Taylor", score: 54, sentiment: "Negative", date: "2026-06-04" },
  { id: "CONV-9085", customer: "Nexus Health", agent: "Emily Watson", score: 88, sentiment: "Positive", date: "2026-06-03" },
];

// 6. Timeline Chat for Side Panel
export const chatReplay = [
  { id: 1, sender: "Agent", role: "agent", text: "Hi, this is Sarah from ConversAudit. How can I help you today?", time: "10:00 AM", sentiment: "positive" },
  { id: 2, sender: "Customer", role: "customer", text: "I'm looking for a tool to audit our sales calls.", time: "10:01 AM", sentiment: "neutral" },
  { id: 3, sender: "Agent", role: "agent", text: "You're in the right place! Our platform uses AI to automatically score and analyze 100% of your calls.", time: "10:02 AM", sentiment: "positive" },
  { id: 4, sender: "Customer", role: "customer", text: "That sounds good, but what about the price? We have a tight budget.", time: "10:04 AM", sentiment: "negative" },
  { id: 5, sender: "Agent", role: "agent", text: "I completely understand budget constraints. Our ROI usually covers the cost within the first 2 months through increased conversion rates. Let me show you a quick breakdown.", time: "10:05 AM", sentiment: "positive" },
  { id: 6, sender: "Customer", role: "customer", text: "Okay, I'd like to see that.", time: "10:06 AM", sentiment: "positive" },
];

// 7. Radar Data for Coaching
export const coachingRadarData = [
  { subject: 'Tone', A: 95, fullMark: 100 },
  { subject: 'Protocol', A: 85, fullMark: 100 },
  { subject: 'Objections', A: 65, fullMark: 100 },
  { subject: 'Follow-Up', A: 90, fullMark: 100 },
  { subject: 'Closing', A: 75, fullMark: 100 },
];

// 8. Failure Points
export const failureHeatmap = [
  { metric: "Greeting", rate: 5 },
  { metric: "Discovery", rate: 45 },
  { metric: "Pitch", rate: 15 },
  { metric: "Objection Handling", rate: 70 },
  { metric: "Closing", rate: 60 },
  { metric: "Follow-Up", rate: 20 },
];

// 9. NLP Entities
export const nlpEntities = {
  products: ["Premium Tier", "Enterprise Plan", "Basic Add-on", "API Access"],
  competitors: ["Gong", "Chorus", "Salesloft", "Outreach"],
  objections: ["Price too high", "Missing feature X", "Not right now", "Need manager approval"],
};

// 10. AI Chat messages
export const aiChatMock = [
  { sender: 'user', text: 'Why did CONV-9084 score poorly?' },
  { sender: 'ai', text: 'Based on the transcript, the agent failed to handle the price objection effectively. They also missed the mandatory closing protocol and did not establish clear next steps for a follow-up. I recommend assigning the "Objection Handling Playbook" module to Robert Taylor.' },
];
