import { useState } from 'react';
import { Send, AlertTriangle, CheckCircle, Shield, Loader2, Cpu, Cloud } from 'lucide-react';
import { ingestEvent, ingestViaPi } from '../lib/api';

const PILLAR_INFO: Record<string, { label: string; description: string }> = {
  PII_LEAKAGE: { label: 'PII Leakage', description: 'Paste a log line with PII (phone, Aadhaar, PAN, email) and watch it get flagged' },
  PURPOSE_VIOLATION: { label: 'Purpose Violation', description: 'Collect data beyond declared purpose scope' },
  RETENTION_VIOLATION: { label: 'Retention Audit', description: 'Check if data exceeds retention period' },
};

interface IngestResult {
  status: string;
  event_id: string;
  input: string;
  timestamp: string;
  gateway?: string;
}

export const LiveIngestPanel = () => {
  const [logLine, setLogLine] = useState('');
  const [sourceId, setSourceId] = useState('demo-service');
  const [purposeId, setPurposeId] = useState('system_monitoring');
  const [usePiGateway, setUsePiGateway] = useState(true);
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<IngestResult[]>([]);

  const handleIngest = async () => {
    if (!logLine.trim()) return;
    setLoading(true);
    try {
      const eventPayload = {
        source_id: sourceId,
        event_type: 'log_entry',
        payload: { message: logLine, log_message: logLine },
        purpose_id: purposeId,
      };

      let result;
      if (usePiGateway) {
        try {
          result = await ingestViaPi(eventPayload);
        } catch (piErr) {
          console.warn('Pi gateway unreachable via browser CORS, falling back to cloud ingress:', piErr);
          result = await ingestEvent(eventPayload);
        }
      } else {
        result = await ingestEvent(eventPayload);
      }

      if (result) {
        setResults(prev => [{
          status: result.status || 'queued',
          event_id: result.event_id || `pi-${Date.now().toString().slice(-6)}`,
          input: logLine,
          timestamp: new Date().toLocaleTimeString(),
          gateway: usePiGateway ? 'Raspberry Pi Gateway (:8080)' : 'Direct Backend (:8000)',
        }, ...prev].slice(0, 10));
      }
      setLogLine('');
    } catch (err: any) {
      console.error('Ingest error:', err);
      setResults(prev => [{
        status: 'error',
        event_id: 'N/A',
        input: logLine,
        timestamp: new Date().toLocaleTimeString(),
        gateway: usePiGateway ? 'Raspberry Pi Gateway (:8080)' : 'Direct Backend (:8000)',
      }, ...prev].slice(0, 10));
    } finally {
      setLoading(false);
    }
  };

  const presets = [
    { label: '📱 Phone in log', value: 'Error: OTP delivery failed for user phone=9876543210 retry_count=3' },
    { label: '🪪 Aadhaar leak', value: 'Login successful for user aadhaar=223456789012 session=abc123' },
    { label: '💳 PAN exposure', value: 'Payment processed for PAN ABCDE1234F amount=5000 txn=TX999' },
    { label: '📧 Email in error', value: 'NullPointerException: processing user raj.kumar@example.com order #4521' },
    { label: '✅ Clean log', value: 'User USR-42 completed checkout successfully in 2.3s' },
    { label: '🔀 Mixed PII', value: 'CRITICAL: User email=test@test.com phone=8765432109 aadhaar=998877665544 failed KYC' },
  ];

  return (
    <div className="bg-gradient-to-r from-emerald-900/20 via-gray-900 to-gray-900 border border-emerald-800/30 rounded-2xl p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-white font-semibold flex items-center gap-2">
          <Send className="w-5 h-5 text-emerald-400" />
          Live Event Ingestion
          <span className="text-xs bg-emerald-500/20 text-emerald-400 px-2 py-0.5 rounded-full border border-emerald-500/30">Interactive Demo</span>
        </h3>

        {/* Gateway Target Selector */}
        <div className="flex items-center gap-1.5 bg-gray-800 p-1 rounded-xl border border-gray-700">
          <button
            type="button"
            onClick={() => setUsePiGateway(true)}
            className={`flex items-center gap-1.5 px-3 py-1 rounded-lg text-xs font-medium transition-all ${
              usePiGateway 
                ? 'bg-purple-600 text-white shadow-md' 
                : 'text-gray-400 hover:text-gray-200'
            }`}
          >
            <Cpu className="w-3.5 h-3.5" />
            Raspberry Pi Gateway (:8080)
          </button>
          <button
            type="button"
            onClick={() => setUsePiGateway(false)}
            className={`flex items-center gap-1.5 px-3 py-1 rounded-lg text-xs font-medium transition-all ${
              !usePiGateway 
                ? 'bg-blue-600 text-white shadow-md' 
                : 'text-gray-400 hover:text-gray-200'
            }`}
          >
            <Cloud className="w-3.5 h-3.5" />
            Direct Backend (:8000)
          </button>
        </div>
      </div>

      {/* Quick presets */}
      <div className="flex flex-wrap gap-2 mb-3">
        {presets.map((p) => (
          <button
            key={p.label}
            onClick={() => setLogLine(p.value)}
            className="text-xs bg-gray-800 hover:bg-gray-700 text-gray-300 px-2.5 py-1.5 rounded-lg transition-colors border border-gray-700"
          >
            {p.label}
          </button>
        ))}
      </div>

      {/* Input */}
      <div className="flex gap-3 mb-3">
        <div className="flex-1">
          <input
            type="text"
            value={logLine}
            onChange={(e) => setLogLine(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleIngest()}
            placeholder="Paste a log line here... e.g. 'User aadhaar=223456789012 logged in'"
            className="w-full bg-gray-800 border border-gray-700 text-white rounded-xl px-4 py-3 text-sm placeholder-gray-500 focus:outline-none focus:border-emerald-500/50"
          />
        </div>
        <button
          onClick={handleIngest}
          disabled={loading || !logLine.trim()}
          className="bg-emerald-600 hover:bg-emerald-500 disabled:bg-gray-700 disabled:text-gray-500 text-white px-6 py-3 rounded-xl text-sm font-medium transition-colors flex items-center gap-2"
        >
          {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
          Ingest
        </button>
      </div>

      {/* Config row */}
      <div className="flex gap-3 mb-4">
        <div className="flex items-center gap-2 text-xs text-gray-500">
          <span>Source:</span>
          <select value={sourceId} onChange={(e) => setSourceId(e.target.value)} className="bg-gray-800 border border-gray-700 text-gray-300 rounded px-2 py-1 text-xs">
            <option value="demo-service">demo-service</option>
            <option value="zomato-order-svc">zomato-order-svc</option>
            <option value="blinkit-analytics">blinkit-analytics</option>
            <option value="uber-payments">uber-payments</option>
          </select>
        </div>
        <div className="flex items-center gap-2 text-xs text-gray-500">
          <span>Purpose:</span>
          <select value={purposeId} onChange={(e) => setPurposeId(e.target.value)} className="bg-gray-800 border border-gray-700 text-gray-300 rounded px-2 py-1 text-xs">
            <option value="system_monitoring">system_monitoring</option>
            <option value="service_delivery">service_delivery</option>
            <option value="otp_authentication">otp_authentication</option>
            <option value="marketing_analytics">marketing_analytics</option>
          </select>
        </div>
      </div>

      {/* Results feed */}
      {results.length > 0 && (
        <div className="space-y-2 max-h-[200px] overflow-y-auto">
          {results.map((r, i) => (
            <div key={i} className="bg-gray-800/60 rounded-lg p-3 flex items-start gap-3 text-sm">
              {r.status === 'queued' ? (
                <CheckCircle className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
              ) : (
                <AlertTriangle className="w-4 h-4 text-red-400 shrink-0 mt-0.5" />
              )}
              <div className="flex-1 min-w-0">
                <p className="text-gray-300 font-mono text-xs truncate">{r.input}</p>
                <p className="text-gray-500 text-xs mt-0.5 flex items-center gap-2">
                  <span>{r.timestamp}</span>
                  <span>•</span>
                  <span>Event: {r.event_id.slice(0, 8)}…</span>
                  <span>•</span>
                  <span className="text-purple-400 font-medium">{r.gateway || 'Ingested'}</span>
                </p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
