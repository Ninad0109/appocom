import { useState, useRef, useEffect } from 'react';
import { Brain, Send, Sparkles, Shield, HelpCircle, MessageSquare, Terminal } from 'lucide-react';
import axios from 'axios';

type Message = {
  role: 'user' | 'ai';
  content: string;
  references?: any[];
  is_ai_generated?: boolean;
};

export const AIChatPage = () => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const suggestedQuestions = [
    { title: 'Aadhaar Leakage Penalties', desc: 'What are statutory liability & fines under DPDPA?', query: 'What are the penalties for Aadhaar leakage under DPDP Act?' },
    { title: 'Purpose Limitation Rules', desc: 'How does Section 6(1) enforce strict consent boundaries?', query: 'Explain purpose limitation and data minimization under DPDP Act 2023.' },
    { title: 'Right to Erasure Process', desc: 'What are the multi-tier erasure compliance requirements?', query: 'How should data fiduciaries handle erasure requests across storage layers under Section 12?' },
    { title: 'Edge Redaction Safeguards', desc: 'How does Section 8(5) relate to edge privacy gateways?', query: 'What security safeguards are required under DPDP Section 8(5) for telemetry logs?' },
  ];

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading]);

  const handleSend = async (question: string) => {
    if (!question.trim()) return;

    const newMessages: Message[] = [...messages, { role: 'user', content: question }];
    setMessages(newMessages);
    setInput('');
    setIsLoading(true);

    try {
      const res = await axios.post('/api/v1/ai/chat', { question });
      setMessages([...newMessages, {
        role: 'ai',
        content: res.data.answer || res.data.explanation || 'No response available.',
        references: res.data.references || [],
        is_ai_generated: res.data.is_ai_generated ?? true,
      }]);
    } catch (err) {
      setMessages([...newMessages, {
        role: 'ai',
        content: '⚠️ Unable to connect to the AI Compliance Agent service. Please ensure the backend is active.',
        is_ai_generated: false,
      }]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-[calc(100vh-4rem)] bg-gray-950 text-gray-100">
      {/* Top Banner */}
      <div className="bg-gradient-to-r from-purple-950/40 via-gray-900 to-gray-950 border-b border-purple-900/20 px-8 py-5 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-purple-600/20 border border-purple-500/30 rounded-xl text-purple-400">
            <Brain className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-white flex items-center gap-2">
              AI Compliance Agent
              <span className="text-xs bg-purple-500/20 text-purple-300 px-2.5 py-0.5 rounded-full border border-purple-500/30 font-medium">
                DPDPA 2023 RAG
              </span>
            </h1>
            <p className="text-xs text-gray-400 mt-0.5">
              Autonomous legal advisor powered by GPT-4o-mini & India DPDP Act Knowledge Base
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 text-xs text-gray-400 bg-gray-900/80 px-3 py-1.5 rounded-lg border border-gray-800">
          <Shield className="w-3.5 h-3.5 text-purple-400" />
          <span>Statutory Ground Truth: 15+ Sections</span>
        </div>
      </div>

      {/* Main Chat Area */}
      <div className="flex-1 overflow-y-auto px-8 py-6 space-y-6 max-w-5xl mx-auto w-full">
        {messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full text-center py-12">
            <div className="w-16 h-16 bg-purple-600/10 border border-purple-500/20 rounded-2xl flex items-center justify-center mb-4">
              <Brain className="w-8 h-8 text-purple-400" />
            </div>
            <h2 className="text-lg font-semibold text-white mb-2">How can I assist your DPDPA compliance review?</h2>
            <p className="text-sm text-gray-400 max-w-md mb-8">
              Ask any question regarding data minimization, unmasked PII risks, statutory penalties, or remediation code implementations.
            </p>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 w-full max-w-3xl text-left">
              {suggestedQuestions.map((q, idx) => (
                <button
                  key={idx}
                  onClick={() => handleSend(q.query)}
                  className="p-4 rounded-xl bg-gray-900/80 border border-gray-800 hover:border-purple-500/40 hover:bg-gray-800/80 transition-all text-left group"
                >
                  <div className="flex items-center gap-2 text-sm font-medium text-white group-hover:text-purple-300 transition-colors">
                    <MessageSquare className="w-4 h-4 text-purple-400" />
                    {q.title}
                  </div>
                  <p className="text-xs text-gray-400 mt-1">{q.desc}</p>
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((m, i) => (
            <div key={i} className={`flex flex-col ${m.role === 'user' ? 'items-end' : 'items-start'} space-y-1`}>
              <div className="flex items-center gap-2 px-1 text-xs text-gray-500">
                {m.role === 'user' ? (
                  <span>You</span>
                ) : (
                  <span className="flex items-center gap-1 text-purple-400 font-medium">
                    <Brain className="w-3.5 h-3.5" /> AI Sentinel Advisor
                  </span>
                )}
              </div>

              <div
                className={`max-w-[85%] rounded-2xl p-5 ${
                  m.role === 'user'
                    ? 'bg-purple-600 text-white rounded-tr-none shadow-lg shadow-purple-950/30'
                    : 'bg-gray-900 border border-gray-800 text-gray-200 rounded-tl-none shadow-lg'
                }`}
              >
                {m.role === 'ai' && (
                  <div className="flex items-center gap-2 mb-3 pb-2 border-b border-gray-800">
                    {m.is_ai_generated ? (
                      <span className="flex items-center gap-1 text-[11px] bg-purple-500/20 text-purple-300 px-2 py-0.5 rounded-full font-medium">
                        <Sparkles className="w-3 h-3 text-purple-400" /> AI Grounded
                      </span>
                    ) : (
                      <span className="text-[11px] bg-gray-800 text-gray-400 px-2 py-0.5 rounded-full font-medium">
                        Deterministic Policy
                      </span>
                    )}
                  </div>
                )}

                <p className="text-sm leading-relaxed whitespace-pre-wrap">{m.content}</p>

                {m.references && m.references.length > 0 && (
                  <div className="mt-4 pt-3 border-t border-gray-800 space-y-1.5">
                    <p className="text-xs font-semibold text-gray-400 flex items-center gap-1.5">
                      <Shield className="w-3.5 h-3.5 text-purple-400" /> DPDPA Statutory References:
                    </p>
                    <div className="grid grid-cols-1 gap-1">
                      {m.references.map((ref: any, idx: number) => (
                        <div key={idx} className="text-xs text-purple-300/90 font-mono bg-purple-950/30 border border-purple-900/30 px-2.5 py-1 rounded">
                          {ref.section} — {ref.title}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          ))
        )}

        {isLoading && (
          <div className="flex items-start space-y-1">
            <div className="bg-gray-900 border border-gray-800 rounded-2xl rounded-tl-none p-4 text-gray-400 flex items-center gap-3">
              <Brain className="w-4 h-4 text-purple-400 animate-pulse" />
              <span className="text-sm">Synthesizing DPDPA legal analysis...</span>
              <div className="flex space-x-1 ml-2">
                <div className="w-1.5 h-1.5 bg-purple-500 rounded-full animate-bounce" />
                <div className="w-1.5 h-1.5 bg-purple-500 rounded-full animate-bounce [animation-delay:0.2s]" />
                <div className="w-1.5 h-1.5 bg-purple-500 rounded-full animate-bounce [animation-delay:0.4s]" />
              </div>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input Bar */}
      <div className="p-6 border-t border-gray-900 bg-gray-950/90 backdrop-blur">
        <div className="max-w-5xl mx-auto w-full">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSend(input);
            }}
            className="relative flex items-center"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask any question about DPDPA compliance, statutory penalties, or remediation..."
              className="w-full bg-gray-900 border border-gray-800 text-white rounded-xl pl-5 pr-14 py-3.5 text-sm focus:outline-none focus:border-purple-500/50 focus:ring-1 focus:ring-purple-500/30 transition-all placeholder-gray-500"
            />
            <button
              type="submit"
              disabled={!input.trim() || isLoading}
              className="absolute right-2.5 p-2 bg-purple-600 hover:bg-purple-500 disabled:bg-gray-800 disabled:text-gray-600 text-white rounded-lg transition-colors shadow-md"
            >
              <Send className="w-4 h-4" />
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};
