import { useState, useRef, useEffect } from 'react';
import { Shield, ShieldAlert, Eye, EyeOff, Send, Play, Pause, ArrowRight, Cpu, Zap, CheckCircle, AlertTriangle, RefreshCw } from 'lucide-react';
import axios from 'axios';

const PI_GATEWAY = 'http://10.119.232.181:8080';

interface RedactionResult {
  id: number;
  timestamp: string;
  source: string;
  raw: string;
  masked: string;
  findings: { entity: string; raw: string; masked: string }[];
  pii_detected: boolean;
}

const SAMPLE_LOGS = [
  { label: '🛒 Order Created', source: 'order-service', log: '🛒 Order created: user=aarav.sharma@gmail.com product=iPhone 15 Pro amount=₹159900 phone=9876543210 shipping_address=42 MG Road, Bengaluru' },
  { label: '🔑 Password Reset', source: 'auth-service', log: '🔑 Password reset requested for email=priya.patel@yahoo.co.in phone=8765432109 — reset token generated, expires in 15 min' },
  { label: '💳 Payment', source: 'payment-service', log: '💳 Stripe payment processed: user=rahul.verma@outlook.com PAN=CDRPV9012M amount=₹64999 txn=txn_847291' },
  { label: '👤 Admin Lookup', source: 'admin-service', log: '👤 Admin fetched user profile: email=ananya.s@hotmail.com aadhaar=556789012345 phone=9988776655 role=user' },
  { label: '✅ Registration', source: 'auth-service', log: '✅ New user registered: name=Ninad Duhan email=ninad.duhan@mit.edu phone=9123456780 whatsapp=+919123456780' },
  { label: '📦 Shipping', source: 'shipping-service', log: '📦 Order Delivered — recipient=Aarav Sharma phone=9876543210 address=15 Connaught Place, New Delhi 110001' },
  { label: '⚠️ Error Log', source: 'order-service', log: '⚠️ NullPointerException: processing user priya.patel@yahoo.co.in — aadhaar=334567890123 on file' },
  { label: '⭐ Review', source: 'review-service', log: '⭐ Review submitted: user=rahul.verma@outlook.com product=MacBook Air M3 rating=5 — user phone=7654321098 stored for follow-up' },
];

const ENTITY_COLORS: Record<string, string> = {
  'IN_AADHAAR': 'bg-red-500/20 text-red-300 border-red-500/30',
  'IN_PAN': 'bg-orange-500/20 text-orange-300 border-orange-500/30',
  'IN_PHONE_NUMBER': 'bg-amber-500/20 text-amber-300 border-amber-500/30',
  'EMAIL_ADDRESS': 'bg-blue-500/20 text-blue-300 border-blue-500/30',
};

const ENTITY_LABELS: Record<string, string> = {
  'IN_AADHAAR': 'Aadhaar',
  'IN_PAN': 'PAN Card',
  'IN_PHONE_NUMBER': 'Phone',
  'EMAIL_ADDRESS': 'Email',
};

export const MaskingMonitorPage = () => {
  const [results, setResults] = useState<RedactionResult[]>([]);
  const [customLog, setCustomLog] = useState('');
  const [isAutoPlaying, setIsAutoPlaying] = useState(false);
  const [piStatus, setPiStatus] = useState<'checking' | 'online' | 'offline'>('checking');
  const autoPlayRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const idCounter = useRef(0);


  // Check Pi gateway status
  useEffect(() => {
    const checkPi = async () => {
      try {
        await axios.get(`${PI_GATEWAY}/health`, { timeout: 3000 });
        setPiStatus('online');
      } catch {
        setPiStatus('offline');
      }
    };
    checkPi();
    const interval = setInterval(checkPi, 15000);
    return () => clearInterval(interval);
  }, []);

  const resultsContainerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    resultsContainerRef.current?.scrollTo({ top: 0, behavior: 'smooth' });
  }, [results]);

  // Cleanup autoplay on unmount
  useEffect(() => {
    return () => { if (autoPlayRef.current) clearInterval(autoPlayRef.current); };
  }, []);

  const sendToGateway = async (logText: string, source: string = 'mern-ecommerce') => {
    try {
      const res = await axios.post(`${PI_GATEWAY}/demo/redact`, { text: logText }, { timeout: 5000 });
      const data = res.data;
      const newResult: RedactionResult = {
        id: ++idCounter.current,
        timestamp: data.timestamp || new Date().toLocaleTimeString(),
        source,
        raw: data.raw,
        masked: data.masked,
        findings: data.findings || [],
        pii_detected: data.pii_detected,
      };
      setResults(prev => [newResult, ...prev].slice(0, 50));
    } catch (err) {
      console.error('Gateway error:', err);
      // Fallback: do client-side mock
      const newResult: RedactionResult = {
        id: ++idCounter.current,
        timestamp: new Date().toLocaleTimeString(),
        source,
        raw: logText,
        masked: logText.replace(/\b\d{12}\b/g, '********XXXX')
                       .replace(/\b[A-Z]{5}\d{4}[A-Z]\b/g, 'XX*****X')
                       .replace(/\b[6-9]\d{9}\b/g, '******XXXX')
                       .replace(/\b[\w.+-]+@[\w-]+\.[\w.]+\b/g, 'x***@***.***'),
        findings: [{ entity: 'OFFLINE_MODE', raw: 'Gateway unreachable', masked: 'Client-side fallback' }],
        pii_detected: true,
      };
      setResults(prev => [newResult, ...prev].slice(0, 50));
    }
  };

  const handleAutoPlay = () => {
    if (isAutoPlaying) {
      if (autoPlayRef.current) clearInterval(autoPlayRef.current);
      autoPlayRef.current = null;
      setIsAutoPlaying(false);
    } else {
      setIsAutoPlaying(true);
      // Send one immediately
      const sample = SAMPLE_LOGS[Math.floor(Math.random() * SAMPLE_LOGS.length)];
      sendToGateway(sample.log, sample.source);
      // Then every 3 seconds
      autoPlayRef.current = setInterval(() => {
        const s = SAMPLE_LOGS[Math.floor(Math.random() * SAMPLE_LOGS.length)];
        sendToGateway(s.log, s.source);
      }, 3000);
    }
  };

  const highlightPII = (text: string, findings: RedactionResult['findings'], mode: 'raw' | 'masked') => {
    if (!findings.length) return <span>{text}</span>;
    
    let result = text;
    const parts: JSX.Element[] = [];
    let lastIdx = 0;

    // Simple approach: highlight each finding value in the text
    findings.forEach((f, i) => {
      const searchVal = mode === 'raw' ? f.raw : f.masked;
      const idx = result.indexOf(searchVal, lastIdx);
      if (idx !== -1) {
        if (idx > lastIdx) {
          parts.push(<span key={`t-${i}`}>{result.slice(lastIdx, idx)}</span>);
        }
        const colorClass = mode === 'raw' 
          ? 'bg-red-500/30 text-red-200 px-1 rounded font-mono' 
          : 'bg-emerald-500/30 text-emerald-200 px-1 rounded font-mono';
        parts.push(<span key={`h-${i}`} className={colorClass} title={`${f.entity}: ${f.raw} → ${f.masked}`}>{searchVal}</span>);
        lastIdx = idx + searchVal.length;
      }
    });
    if (lastIdx < result.length) {
      parts.push(<span key="end">{result.slice(lastIdx)}</span>);
    }
    return <>{parts.length > 0 ? parts : text}</>;
  };

  const totalPII = results.reduce((sum, r) => sum + r.findings.length, 0);
  const totalClean = results.filter(r => !r.pii_detected).length;

  return (
    <div className="flex flex-col h-[calc(100vh-4rem)] bg-gray-950 text-gray-100">
      {/* Header */}
      <div className="bg-gradient-to-r from-red-950/30 via-gray-900 to-emerald-950/30 border-b border-gray-800 px-8 py-5 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-red-500/20 border border-red-500/30 rounded-xl">
            <Eye className="w-6 h-6 text-red-400" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-white flex items-center gap-2">
              Live Masking Monitor
              <span className="text-xs bg-red-500/20 text-red-300 px-2.5 py-0.5 rounded-full border border-red-500/30 font-medium">
                MERN Ecommerce Logs
              </span>
            </h1>
            <p className="text-xs text-gray-400 mt-0.5">
              Real-time PII detection & masking comparison — Edge Gateway Perimeter
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {/* Pi Status */}
          <div className={`flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-medium border ${
            piStatus === 'online' ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30' :
            piStatus === 'offline' ? 'bg-red-500/10 text-red-400 border-red-500/30' :
            'bg-gray-800 text-gray-400 border-gray-700'
          }`}>
            <Cpu className="w-3.5 h-3.5" />
            <span className={`w-2 h-2 rounded-full ${piStatus === 'online' ? 'bg-emerald-500 animate-pulse' : piStatus === 'offline' ? 'bg-red-500' : 'bg-gray-500'}`} />
            Pi Gateway {piStatus}
          </div>

          {/* Stats */}
          <div className="flex items-center gap-4 bg-gray-900/80 px-4 py-1.5 rounded-lg border border-gray-800 text-xs">
            <span className="text-gray-400">Logs: <span className="text-white font-bold">{results.length}</span></span>
            <span className="text-red-400">PII Found: <span className="text-white font-bold">{totalPII}</span></span>
            <span className="text-emerald-400">Clean: <span className="text-white font-bold">{totalClean}</span></span>
          </div>
        </div>
      </div>

      {/* Controls */}
      <div className="px-8 py-4 border-b border-gray-800 space-y-3">
        {/* Sample log buttons */}
        <div className="flex flex-wrap gap-2">
          {SAMPLE_LOGS.map((s, i) => (
            <button
              key={i}
              onClick={() => sendToGateway(s.log, s.source)}
              className="text-xs bg-gray-900 hover:bg-gray-800 text-gray-300 px-3 py-1.5 rounded-lg transition-colors border border-gray-800 hover:border-gray-700"
            >
              {s.label}
            </button>
          ))}
        </div>

        {/* Custom input + Auto-play */}
        <div className="flex gap-3">
          <input
            type="text"
            value={customLog}
            onChange={(e) => setCustomLog(e.target.value)}
            onKeyDown={(e) => { if (e.key === 'Enter' && customLog.trim()) { sendToGateway(customLog, 'custom-input'); setCustomLog(''); } }}
            placeholder="Paste any log line (e.g., from your MERN app) to see PII masking..."
            className="flex-1 bg-gray-900 border border-gray-800 text-white rounded-xl px-4 py-2.5 text-sm placeholder-gray-500 focus:outline-none focus:border-red-500/50"
          />
          <button
            onClick={() => { if (customLog.trim()) { sendToGateway(customLog, 'custom-input'); setCustomLog(''); } }}
            disabled={!customLog.trim()}
            className="bg-red-600 hover:bg-red-500 disabled:bg-gray-800 disabled:text-gray-500 text-white px-5 py-2.5 rounded-xl text-sm font-medium transition-colors flex items-center gap-2"
          >
            <Send className="w-4 h-4" /> Mask
          </button>
          <button
            onClick={handleAutoPlay}
            className={`px-5 py-2.5 rounded-xl text-sm font-medium transition-colors flex items-center gap-2 ${
              isAutoPlaying
                ? 'bg-amber-600 hover:bg-amber-500 text-white'
                : 'bg-emerald-600 hover:bg-emerald-500 text-white'
            }`}
          >
            {isAutoPlaying ? <><Pause className="w-4 h-4" /> Stop Stream</> : <><Play className="w-4 h-4" /> Auto Stream</>}
          </button>
          {results.length > 0 && (
            <button
              onClick={() => setResults([])}
              className="px-3 py-2.5 rounded-xl text-sm text-gray-400 hover:text-white bg-gray-900 border border-gray-800 hover:border-gray-700 transition-colors"
              title="Clear all"
            >
              <RefreshCw className="w-4 h-4" />
            </button>
          )}
        </div>
      </div>

      {/* Results */}
      <div ref={resultsContainerRef} className="flex-1 overflow-y-auto px-8 py-4 space-y-4">
        {results.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full text-center py-12 opacity-60">
            <div className="w-16 h-16 bg-gray-800 rounded-2xl flex items-center justify-center mb-4">
              <EyeOff className="w-8 h-8 text-gray-600" />
            </div>
            <h3 className="text-gray-400 font-medium">No logs analyzed yet</h3>
            <p className="text-gray-500 text-sm mt-1">Click a sample log or start Auto Stream to see real-time PII masking</p>
          </div>
        ) : (
          results.map((r) => (
            <div key={r.id} className="bg-gray-900/80 border border-gray-800 rounded-2xl overflow-hidden">
              {/* Header */}
              <div className="flex items-center justify-between px-5 py-3 border-b border-gray-800/50 bg-gray-900">
                <div className="flex items-center gap-3">
                  {r.pii_detected ? (
                    <ShieldAlert className="w-4 h-4 text-red-400" />
                  ) : (
                    <Shield className="w-4 h-4 text-emerald-400" />
                  )}
                  <span className="text-xs font-medium text-gray-300">{r.source}</span>
                  <span className="text-xs text-gray-500">{r.timestamp}</span>
                </div>
                <div className="flex items-center gap-2">
                  {r.pii_detected ? (
                    <span className="text-xs bg-red-500/20 text-red-300 px-2 py-0.5 rounded-full border border-red-500/30 font-medium">
                      {r.findings.length} PII Masked
                    </span>
                  ) : (
                    <span className="text-xs bg-emerald-500/20 text-emerald-300 px-2 py-0.5 rounded-full border border-emerald-500/30 font-medium">
                      Clean
                    </span>
                  )}
                </div>
              </div>

              {/* Before / After Comparison */}
              <div className="grid grid-cols-2 divide-x divide-gray-800">
                {/* RAW (Before) */}
                <div className="p-4">
                  <div className="flex items-center gap-2 mb-2">
                    <Eye className="w-3.5 h-3.5 text-red-400" />
                    <span className="text-xs font-semibold text-red-400 uppercase tracking-wide">Before — Raw Log</span>
                  </div>
                  <p className="text-xs text-gray-300 font-mono leading-relaxed break-all">
                    {highlightPII(r.raw, r.findings, 'raw')}
                  </p>
                </div>

                {/* MASKED (After) */}
                <div className="p-4 bg-emerald-950/10">
                  <div className="flex items-center gap-2 mb-2">
                    <EyeOff className="w-3.5 h-3.5 text-emerald-400" />
                    <span className="text-xs font-semibold text-emerald-400 uppercase tracking-wide">After — Masked Output</span>
                  </div>
                  <p className="text-xs text-gray-300 font-mono leading-relaxed break-all">
                    {highlightPII(r.masked, r.findings, 'masked')}
                  </p>
                </div>
              </div>

              {/* Entity Tags */}
              {r.findings.length > 0 && (
                <div className="px-5 py-2.5 border-t border-gray-800/50 flex items-center gap-2 flex-wrap">
                  <span className="text-[10px] text-gray-500 uppercase font-semibold mr-1">Detected:</span>
                  {r.findings.map((f, i) => (
                    <span
                      key={i}
                      className={`text-[10px] px-2 py-0.5 rounded-full border font-medium ${ENTITY_COLORS[f.entity] || 'bg-gray-700 text-gray-300 border-gray-600'}`}
                    >
                      {ENTITY_LABELS[f.entity] || f.entity}: {f.raw} → {f.masked}
                    </span>
                  ))}
                </div>
              )}
            </div>
          ))
        )}

      </div>
    </div>
  );
};
