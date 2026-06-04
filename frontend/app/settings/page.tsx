'use client';

import { useState, useEffect } from 'react';

export default function SettingsPage() {
  const [mode, setMode] = useState('auto');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchSettings();
  }, []);

  const fetchSettings = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/v1/settings');
      const data = await response.json();
      setMode(data.data.inference_mode);
    } catch (error) {
      console.error('Failed to fetch settings:', error);
    }
  };

  const updateMode = async (newMode: string) => {
    setLoading(true);
    try {
      const response = await fetch('http://localhost:8000/api/v1/settings/inference-mode', {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ mode: newMode }),
      });

      if (!response.ok) throw new Error('Failed to update mode');

      const data = await response.json();
      setMode(data.data.inference_mode);
    } catch (error) {
      console.error('Failed to update mode:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-slate-100">
      {/* Header */}
      <header className="bg-white border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <a href="/" className="text-slate-600 hover:text-slate-900">
            ← Back to Home
          </a>
        </div>
      </header>

      <main className="max-w-2xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-slate-900 mb-2">Settings</h1>
          <p className="text-slate-600">Configure CarbonSphere AI preferences</p>
        </div>

        {/* Inference Mode Section */}
        <div className="bg-white rounded-lg shadow-sm border border-slate-200 p-6">
          <h2 className="text-lg font-semibold text-slate-900 mb-4">Inference Mode</h2>
          <p className="text-sm text-slate-600 mb-6">
            Select how the AI models should run. GPU mode requires CUDA-compatible hardware.
            BYOK mode uses your own LLM API keys.
          </p>

          <div className="space-y-3">
            <label className={`flex items-center p-4 border rounded-lg cursor-pointer transition ${mode === 'auto' ? 'border-emerald-500 bg-emerald-50' : 'border-slate-200 hover:border-slate-300'}`}>
              <input
                type="radio"
                name="mode"
                value="auto"
                checked={mode === 'auto'}
                onChange={(e) => updateMode(e.target.value)}
                disabled={loading}
                className="w-4 h-4 text-emerald-600"
              />
              <div className="ml-3 flex-1">
                <div className="font-medium text-slate-900">Auto (Recommended)</div>
                <div className="text-sm text-slate-600">Automatically detect GPU availability</div>
              </div>
              {mode === 'auto' && (
                <span className="text-xs bg-emerald-100 text-emerald-700 px-2 py-1 rounded">Active</span>
              )}
            </label>

            <label className={`flex items-center p-4 border rounded-lg cursor-pointer transition ${mode === 'gpu' ? 'border-emerald-500 bg-emerald-50' : 'border-slate-200 hover:border-slate-300'}`}>
              <input
                type="radio"
                name="mode"
                value="gpu"
                checked={mode === 'gpu'}
                onChange={(e) => updateMode(e.target.value)}
                disabled={loading}
                className="w-4 h-4 text-emerald-600"
              />
              <div className="ml-3 flex-1">
                <div className="font-medium text-slate-900">GPU Mode</div>
                <div className="text-sm text-slate-600">Fine-tuned models (requires CUDA GPU, 8GB+ VRAM)</div>
              </div>
              {mode === 'gpu' && (
                <span className="text-xs bg-emerald-100 text-emerald-700 px-2 py-1 rounded">Active</span>
              )}
            </label>

            <label className={`flex items-center p-4 border rounded-lg cursor-pointer transition ${mode === 'byok' ? 'border-emerald-500 bg-emerald-50' : 'border-slate-200 hover:border-slate-300'}`}>
              <input
                type="radio"
                name="mode"
                value="byok"
                checked={mode === 'byok'}
                onChange={(e) => updateMode(e.target.value)}
                disabled={loading}
                className="w-4 h-4 text-emerald-600"
              />
              <div className="ml-3 flex-1">
                <div className="font-medium text-slate-900">BYOK Fallback</div>
                <div className="text-sm text-slate-600">CPU-only mode with LLM API integration</div>
              </div>
              {mode === 'byok' && (
                <span className="text-xs bg-emerald-100 text-emerald-700 px-2 py-1 rounded">Active</span>
              )}
            </label>
          </div>
        </div>

        {/* API Keys Section */}
        <div className="bg-white rounded-lg shadow-sm border border-slate-200 p-6 mt-6">
          <h2 className="text-lg font-semibold text-slate-900 mb-4">LLM API Keys (BYOK Mode)</h2>
          <p className="text-sm text-slate-600 mb-4">
            Add your LLM provider API keys for enhanced reasoning in BYOK mode.
            Keys are stored locally and never sent to our servers.
          </p>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-2">
                OpenAI API Key (Optional)
              </label>
              <input
                type="password"
                placeholder="sk-..."
                className="w-full px-3 py-2 border border-slate-300 rounded-md focus:outline-none focus:ring-2 focus:ring-emerald-500"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-700 mb-2">
                Anthropic API Key (Optional)
              </label>
              <input
                type="password"
                placeholder="sk-ant-..."
                className="w-full px-3 py-2 border border-slate-300 rounded-md focus:outline-none focus:ring-2 focus:ring-emerald-500"
              />
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
