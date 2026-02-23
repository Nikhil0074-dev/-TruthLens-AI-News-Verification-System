import { useState } from 'react'
import { Shield, Search, AlertCircle, CheckCircle, XCircle, HelpCircle, Loader2 } from 'lucide-react'
import axios from 'axios'

interface VerdictResult {
  verdict: string
  confidence: number
  reasoning: string
  supporting_sources: number
  refuting_sources: number
  neutral_sources: number
}

interface Evidence {
  title: string
  source: string
  url: string
  stance: string
  credibility_score: number
}

interface QuickVerifyResponse {
  claim: string
  extracted: any
  queries: string[]
  evidence: Evidence[]
  verdict: VerdictResult
}

function App() {
  const [claim, setClaim] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<QuickVerifyResponse | null>(null)
  const [error, setError] = useState('')

  const verifyClaim = async () => {
    if (!claim.trim()) return
    
    setLoading(true)
    setError('')
    setResult(null)
    
    try {
      const response = await axios.post<QuickVerifyResponse>('/api/v1/claims/quick-verify', {
        text: claim
      })
      setResult(response.data)
    } catch (err: any) {
      // Handle non-JSON error responses properly
      let errorMessage = 'Failed to verify claim'
      
      if (err.response) {
        // Server responded with error
        if (err.response.data?.detail) {
          errorMessage = err.response.data.detail
        } else if (typeof err.response.data === 'string') {
          errorMessage = err.response.data
        } else {
          errorMessage = `Server error: ${err.response.status} ${err.response.statusText}`
        }
      } else if (err.request) {
        // Request made but no response
        errorMessage = 'No response from server. Please check if the backend is running.'
      } else if (err.message) {
        // Error in request setup
        errorMessage = err.message
      }
      
      setError(errorMessage)
    } finally {
      setLoading(false)
    }
  }

  const getVerdictIcon = (verdict: string) => {
    switch (verdict) {
      case 'true':
        return <CheckCircle className="w-8 h-8 text-green-500" />
      case 'false':
        return <XCircle className="w-8 h-8 text-red-500" />
      case 'misleading':
        return <AlertCircle className="w-8 h-8 text-yellow-500" />
      default:
        return <HelpCircle className="w-8 h-8 text-gray-500" />
    }
  }

  const getVerdictColor = (verdict: string) => {
    switch (verdict) {
      case 'true':
        return 'bg-green-500'
      case 'false':
        return 'bg-red-500'
      case 'misleading':
        return 'bg-yellow-500'
      default:
        return 'bg-gray-500'
    }
  }

  const getStanceColor = (stance: string) => {
    switch (stance) {
      case 'supports':
        return 'text-green-600 bg-green-100'
      case 'refutes':
        return 'text-red-600 bg-red-100'
      default:
        return 'text-gray-600 bg-gray-100'
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900">
      {/* Header */}
      <header className="border-b border-slate-700 bg-slate-900/50 backdrop-blur">
        <div className="max-w-6xl mx-auto px-4 py-4 flex items-center gap-3">
          <Shield className="w-8 h-8 text-cyan-400" />
          <h1 className="text-2xl font-bold text-white">TruthLens</h1>
          <span className="text-slate-400">AI News Verification</span>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-4 py-8">
        {/* Search Section */}
        <section className="mb-12">
          <div className="bg-slate-800/50 rounded-2xl p-6 border border-slate-700">
            <label className="block text-sm font-medium text-slate-300 mb-2">
              Enter a news claim to verify
            </label>
            <div className="flex gap-3">
              <input
                type="text"
                value={claim}
                onChange={(e) => setClaim(e.target.value)}
                placeholder="e.g., Scientists find cure for all cancers in blueberries"
                className="flex-1 px-4 py-3 bg-slate-900 border border-slate-600 rounded-lg text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-cyan-500"
                onKeyDown={(e) => e.key === 'Enter' && verifyClaim()}
              />
              <button
                onClick={verifyClaim}
                disabled={loading || !claim.trim()}
                className="px-6 py-3 bg-cyan-500 hover:bg-cyan-600 disabled:bg-slate-600 text-white font-medium rounded-lg flex items-center gap-2 transition-colors"
              >
                {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <Search className="w-5 h-5" />}
                Verify
              </button>
            </div>
          </div>
        </section>

        {/* Error Message */}
        {error && (
          <div className="mb-8 p-4 bg-red-500/20 border border-red-500/50 rounded-lg text-red-300">
            {error}
          </div>
        )}

        {/* Results */}
        {result && (
          <div className="space-y-6">
            {/* Verdict Card */}
            <section className="bg-slate-800/50 rounded-2xl p-6 border border-slate-700">
              <div className="flex items-start gap-4">
                {getVerdictIcon(result.verdict.verdict)}
                <div className="flex-1">
                  <h2 className="text-xl font-semibold text-white mb-2">
                    Verdict: {result.verdict.verdict.charAt(0).toUpperCase() + result.verdict.verdict.slice(1)}
                  </h2>
                  
                  {/* Confidence Bar */}
                  <div className="mb-4">
                    <div className="flex justify-between text-sm text-slate-400 mb-1">
                      <span>Confidence</span>
                      <span>{result.verdict.confidence}%</span>
                    </div>
                    <div className="h-3 bg-slate-700 rounded-full overflow-hidden">
                      <div
                        className={`h-full ${getVerdictColor(result.verdict.verdict)} transition-all`}
                        style={{ width: `${result.verdict.confidence}%` }}
                      />
                    </div>
                  </div>

                  <p className="text-slate-300 leading-relaxed">
                    {result.verdict.reasoning}
                  </p>

                  {/* Source Counts */}
                  <div className="flex gap-4 mt-4 text-sm">
                    <span className="text-green-400">✓ {result.verdict.supporting_sources} Supporting</span>
                    <span className="text-red-400">✗ {result.verdict.refuting_sources} Refuting</span>
                    <span className="text-gray-400">○ {result.verdict.neutral_sources} Neutral</span>
                  </div>
                </div>
              </div>
            </section>

            {/* Extracted Claim Info */}
            {result.extracted && (
              <section className="bg-slate-800/30 rounded-xl p-4 border border-slate-700">
                <h3 className="text-sm font-medium text-slate-400 mb-2">Claim Analysis</h3>
                <div className="flex gap-3 flex-wrap">
                  {result.extracted.entities && result.extracted.entities.length > 0 && (
                    <div>
                      <span className="text-xs text-slate-500">Entities:</span>
                      <span className="text-slate-300 ml-2">{result.extracted.entities.join(', ')}</span>
                    </div>
                  )}
                  {result.extracted.claim_type && (
                    <div>
                      <span className="text-xs text-slate-500">Type:</span>
                      <span className="text-cyan-400 ml-2 capitalize">{result.extracted.claim_type}</span>
                    </div>
                  )}
                  {result.extracted.urgency_level && (
                    <div>
                      <span className="text-xs text-slate-500">Urgency:</span>
                      <span className={`ml-2 capitalize ${
                        result.extracted.urgency_level === 'high' ? 'text-red-400' : 
                        result.extracted.urgency_level === 'medium' ? 'text-yellow-400' : 'text-green-400'
                      }`}>{result.extracted.urgency_level}</span>
                    </div>
                  )}
                </div>
              </section>
            )}

            {/* Evidence Table */}
            {result.evidence && result.evidence.length > 0 && (
              <section>
                <h3 className="text-lg font-semibold text-white mb-4">Evidence Sources</h3>
                <div className="space-y-3">
                  {result.evidence.map((item, index) => (
                    <div
                      key={index}
                      className="bg-slate-800/50 rounded-xl p-4 border border-slate-700 hover:border-slate-600 transition-colors"
                    >
                      <div className="flex items-start justify-between gap-4">
                        <div className="flex-1 min-w-0">
                          <a
                            href={item.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-cyan-400 hover:underline font-medium block truncate"
                          >
                            {item.title || 'Untitled'}
                          </a>
                          <p className="text-sm text-slate-400 mt-1">{item.source}</p>
                        </div>
                        <div className="flex items-center gap-3">
                          <span className={`px-2 py-1 rounded text-xs font-medium ${getStanceColor(item.stance)}`}>
                            {item.stance}
                          </span>
                          <div className="text-right">
                            <div className="text-xs text-slate-500">Credibility</div>
                            <div className="text-sm font-medium text-white">{item.credibility_score}/10</div>
                          </div>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </section>
            )}

            {/* Search Queries */}
            {result.queries && result.queries.length > 0 && (
              <section className="bg-slate-800/30 rounded-xl p-4 border border-slate-700">
                <h3 className="text-sm font-medium text-slate-400 mb-2">Search Queries Used</h3>
                <div className="flex gap-2 flex-wrap">
                  {result.queries.map((query, index) => (
                    <span
                      key={index}
                      className="px-3 py-1 bg-slate-700 rounded-full text-sm text-slate-300"
                    >
                      {query}
                    </span>
                  ))}
                </div>
              </section>
            )}
          </div>
        )}

        {/* Empty State */}
        {!result && !loading && !error && (
          <div className="text-center py-16">
            <Shield className="w-16 h-16 text-slate-600 mx-auto mb-4" />
            <h2 className="text-xl font-medium text-slate-400 mb-2">
              Verify any news claim
            </h2>
            <p className="text-slate-500 max-w-md mx-auto">
              Enter a news headline or claim above and our AI will search for evidence 
              from multiple sources to determine its accuracy.
            </p>
          </div>
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-700 mt-12 py-6">
        <div className="max-w-6xl mx-auto px-4 text-center text-slate-500 text-sm">
          TruthLens - AI News Verification System
        </div>
      </footer>
    </div>
  )
}

export default App
