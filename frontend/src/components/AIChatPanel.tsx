import { useState, useRef, useEffect } from 'react';
import { Brain, X, Send, Sparkles } from 'lucide-react';
import axios from 'axios';

type Message = {
  role: 'user' | 'ai';
  content: string;
  references?: any[];
  is_ai_generated?: boolean;
};

export const AIChatPanel = ({ isOpen, onClose }: { isOpen: boolean; onClose: () => void }) => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const suggestedQuestions = [
    'What are the penalties for Aadhaar leakage?',
    'Explain purpose limitation under DPDP',
    'How should we handle erasure requests?'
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
        content: res.data.answer || res.data.explanation,
        references: res.data.references,
        is_ai_generated: res.data.is_ai_generated
      }]);
    } catch (err) {
      setMessages([...newMessages, { role: 'ai', content: 'Sorry, I encountered an error connecting to the AI service.' }]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className={`fixed inset-y-0 right-0 w-[450px] bg-gray-900 border-l border-gray-800 shadow-2xl transform transition-transform duration-300 z-50 flex flex-col ${isOpen ? 'translate-x-0' : 'translate-x-full'}`}>
      <div className="flex items-center justify-between p-4 border-b border-gray-800 bg-gray-900/95 backdrop-blur">
        <div className="flex items-center gap-2 text-purple-400">
          <Brain className="w-5 h-5" />
          <h2 className="font-semibold text-white">AI Compliance Agent</h2>
        </div>
        <button onClick={onClose} className="text-gray-400 hover:text-white transition-colors">
          <X className="w-5 h-5" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 ? (
          <div className="text-center py-8">
            <Brain className="w-12 h-12 text-purple-500/20 mx-auto mb-3" />
            <p className="text-gray-400 text-sm mb-4">How can I help you with DPDP compliance today?</p>
            <div className="space-y-2">
              {suggestedQuestions.map((q, i) => (
                <button 
                  key={i}
                  onClick={() => handleSend(q)}
                  className="w-full text-left text-sm bg-gray-800 hover:bg-gray-700 text-gray-300 p-3 rounded-lg border border-gray-700 transition-colors"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((m, i) => (
            <div key={i} className={`flex flex-col ${m.role === 'user' ? 'items-end' : 'items-start'}`}>
              <div className={`max-w-[85%] rounded-xl p-3 ${
                m.role === 'user' 
                  ? 'bg-purple-600 text-white rounded-tr-none' 
                  : 'bg-gray-800 text-gray-200 border border-gray-700 rounded-tl-none'
              }`}>
                {m.role === 'ai' && (
                  <div className="flex items-center gap-2 mb-2">
                    {m.is_ai_generated ? (
                      <span className="flex items-center gap-1 text-[10px] bg-purple-500/20 text-purple-400 px-2 py-0.5 rounded-full">
                        <Sparkles className="w-3 h-3" /> AI Generated
                      </span>
                    ) : (
                      <span className="text-[10px] bg-gray-700 text-gray-400 px-2 py-0.5 rounded-full">
                        Deterministic
                      </span>
                    )}
                  </div>
                )}
                <p className="text-sm whitespace-pre-wrap">{m.content}</p>
                {m.references && m.references.length > 0 && (
                  <div className="mt-3 pt-2 border-t border-gray-700/50 space-y-1">
                    <p className="text-[10px] text-gray-500">References:</p>
                    {m.references.map((ref, idx) => (
                      <p key={idx} className="text-[10px] text-gray-400 font-mono">
                        {ref.section} — {ref.title}
                      </p>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))
        )}
        {isLoading && (
          <div className="flex items-start">
            <div className="bg-gray-800 border border-gray-700 rounded-xl rounded-tl-none p-4 max-w-[85%] text-gray-400 flex items-center gap-2 text-sm">
              <div className="flex space-x-1">
                <div className="w-1.5 h-1.5 bg-gray-500 rounded-full animate-bounce" />
                <div className="w-1.5 h-1.5 bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }} />
                <div className="w-1.5 h-1.5 bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '0.4s' }} />
              </div>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      <div className="p-4 border-t border-gray-800 bg-gray-900">
        <form 
          onSubmit={(e) => { e.preventDefault(); handleSend(input); }}
          className="relative flex items-center"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about DPDP compliance..."
            className="w-full bg-gray-800 border border-gray-700 text-white rounded-xl pl-4 pr-12 py-3 text-sm focus:outline-none focus:border-purple-500/50 focus:ring-1 focus:ring-purple-500/20"
          />
          <button
            type="submit"
            disabled={!input.trim() || isLoading}
            className="absolute right-2 p-1.5 bg-purple-600 hover:bg-purple-500 disabled:bg-gray-700 disabled:text-gray-500 text-white rounded-lg transition-colors"
          >
            <Send className="w-4 h-4" />
          </button>
        </form>
      </div>
    </div>
  );
};
