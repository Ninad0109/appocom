import { useState } from 'react';
import { Send, AlertTriangle, CheckCircle, Shield, Loader2 } from 'lucide-react';
import { ingestEvent } from '../lib/api';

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
}

export const LiveIngestPanel = () => {
  const [logLine, setLogLine] = useState('');
  const [sourceId, setSourceId] = useState('demo-service');
  const [purposeId, setPurposeId] = useState('system_monitoring');
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<IngestResult[]>([]);

  const handleIngest = async () => {
    if (!logLine.trim()) return;
    setLoading(true);
    try {
      const result = await ingestEvent({
        source_id: sourceId,
        event_type: 'log_entry',
        payload: { message: logLine, log_message: logLine },
        purpose_id: purposeId,
      });
      if (result) {
        setResults(prev => [{
          status: result.status || 'queued',
          event_id: result.event_id || `evt-${Date.now()}`,
          input: logLine,
          timestamp: new Date().toLocaleTimeString(),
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
                <p className="text-gray-500 text-xs mt-0.5">
                  {r.timestamp} • Event: {r.event_id.slice(0, 8)}… • Queued for compliance check
                </p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
