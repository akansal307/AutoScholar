export const API = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

// Local: real mode by default. On Vercel set VITE_DEFAULT_DEMO=true so visitors start in demo mode.
export const DEFAULT_DEMO = import.meta.env.VITE_DEFAULT_DEMO === 'true'

export const AGENTS = [
  { id: 'planner', name: 'Planner', color: '#a78bfa', blurb: 'Splits the topic into questions' },
  { id: 'search', name: 'Search', color: '#34d399', blurb: 'Finds relevant papers' },
  { id: 'reader', name: 'Reader', color: '#60a5fa', blurb: 'Reads and indexes the papers' },
  { id: 'analyst', name: 'Analyst', color: '#fb923c', blurb: 'Groups and ranks by theme' },
  { id: 'writer', name: 'Writer', color: '#fbbf24', blurb: 'Writes the literature review' },
  { id: 'critic', name: 'Critic', color: '#f87171', blurb: 'Checks claims against sources' },
]

export const EXAMPLES = [
  'Graph neural networks for drug discovery',
  'Detecting AI-generated misinformation',
  'Retrieval-augmented generation for QA',
]
