import { useState } from 'react';
import axios from 'axios';
import { Send, Heart, HeartPulse, Stethoscope } from 'lucide-react';

function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const sendMessage = async (e) => {
    e.preventDefault();
    if (!input.trim()) return;

    const userMsg = { role: 'user', content: input };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setIsLoading(true);

    try {
      const formData = new FormData();
      formData.append('message', input);
      const res = await axios.post('/consult', formData);
      const botMsg = { role: 'bot', content: res.data.reply };
      setMessages((prev) => [...prev, botMsg]);
    } catch {
      const errorMsg = { role: 'bot', content: 'There was an error connecting to the server.' };
      setMessages((prev) => [...prev, errorMsg]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-brand-slate text-gray-100 font-sans selection:bg-brand-teal selection:text-white flex flex-col items-center">
      <header className="w-full bg-slate-900 border-b border-slate-800 shadow-md p-6 flex justify-center items-center gap-3">
        <HeartPulse className="w-8 h-8 text-brand-teal" />
        <h1 className="text-2xl font-bold bg-gradient-to-r from-brand-teal to-teal-200 bg-clip-text text-transparent">CardioAssist AI</h1>
      </header>

      <main className="flex-1 w-full max-w-3xl p-4 flex flex-col">
        <div className="flex-1 overflow-y-auto mb-4 p-6 bg-slate-800/50 backdrop-blur-sm rounded-2xl border border-slate-700/50 shadow-2xl flex flex-col gap-4">
          {messages.length === 0 && (
            <div className="h-full flex flex-col items-center justify-center text-slate-400 gap-4">
              <Stethoscope className="w-16 h-16 text-brand-teal/50" />
              <p className="text-lg">I am your specialized Cardiology Assistant.</p>
              <p className="text-sm">Ask me about heart health, blood pressure, or chest pains.</p>
            </div>
          )}
          {messages.map((msg, i) => (
            <div key={i} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-[80%] rounded-2xl p-4 shadow-sm ${msg.role === 'user' ? 'bg-brand-teal text-white rounded-br-none' : 'bg-slate-700 text-gray-100 rounded-bl-none border border-slate-600'}`}>
                {msg.content}
              </div>
            </div>
          ))}
          {isLoading && (
            <div className="flex justify-start">
              <div className="bg-slate-700 text-gray-100 rounded-2xl rounded-bl-none border border-slate-600 p-4 shadow-sm flex items-center gap-2">
                <Heart className="w-4 h-4 text-brand-teal animate-pulse" />
                <span className="text-sm text-slate-300">Analyzing...</span>
              </div>
            </div>
          )}
        </div>

        <form onSubmit={sendMessage} className="relative w-full shadow-2xl">
          <input
            type="text"
            className="w-full bg-slate-800 border border-slate-700 rounded-full py-4 pl-6 pr-14 text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-brand-teal focus:border-transparent transition-all"
            placeholder="Ask a question about cardiology..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={isLoading}
          />
          <button
            type="submit"
            disabled={isLoading || !input.trim()}
            className="absolute right-2 top-2 bottom-2 bg-brand-teal p-3 hover:bg-teal-500 rounded-full text-white transition-colors disabled:opacity-50 disabled:hover:bg-brand-teal flex items-center justify-center"
          >
            <Send className="w-5 h-5" />
          </button>
        </form>
      </main>
    </div>
  );
}

export default App;
