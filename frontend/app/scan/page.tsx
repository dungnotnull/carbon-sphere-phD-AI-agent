'use client';

import { useState } from 'react';

export default function ScanPage() {
  const [file, setFile] = useState<File | null>(null);
  const [isScanning, setIsScanning] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = e.target.files?.[0];
    if (selectedFile && selectedFile.type === 'application/pdf') {
      setFile(selectedFile);
      setError(null);
    } else {
      setError('Please select a PDF file');
    }
  };

  const handleScan = async () => {
    if (!file) return;

    setIsScanning(true);
    setError(null);

    try {
      const formData = new FormData();
      formData.append('pdf_file', file);

      const response = await fetch('http://localhost:8000/api/v1/projects/scan', {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        throw new Error('Scan failed');
      }

      const data = await response.json();
      setResult(data.data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Scan failed');
    } finally {
      setIsScanning(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-slate-100">
      {/* Header */}
      <header className="bg-white border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <Link href="/" className="text-slate-600 hover:text-slate-900">
            ← Back to Home
          </Link>
        </div>
      </header>

      <main className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-slate-900 mb-2">Project Integrity Scanner</h1>
          <p className="text-slate-600">
            Upload a project document (PDD, monitoring report, etc.) to receive an integrity assessment.
          </p>
        </div>

        {!result ? (
          <div className="bg-white rounded-lg shadow-sm border border-slate-200 p-8">
            {/* File Upload */}
            <div className="mb-6">
              <label className="block text-sm font-medium text-slate-700 mb-2">
                Project Document (PDF)
              </label>
              <input
                type="file"
                accept=".pdf"
                onChange={handleFileSelect}
                className="block w-full text-sm text-slate-600 file:mr-4 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-medium file:bg-emerald-50 file:text-emerald-700 hover:file:bg-emerald-100"
              />
            </div>

            {/* Coordinates (Optional) */}
            <div className="grid grid-cols-2 gap-4 mb-6">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-2">
                  Latitude (Optional)
                </label>
                <input
                  type="number"
                  step="0.0001"
                  placeholder="-3.5"
                  className="w-full px-3 py-2 border border-slate-300 rounded-md focus:outline-none focus:ring-2 focus:ring-emerald-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-2">
                  Longitude (Optional)
                </label>
                <input
                  type="number"
                  step="0.0001"
                  placeholder="-63.0"
                  className="w-full px-3 py-2 border border-slate-300 rounded-md focus:outline-none focus:ring-2 focus:ring-emerald-500"
                />
              </div>
            </div>

            {/* Error */}
            {error && (
              <div className="mb-4 p-3 bg-red-50 border border-red-200 text-red-700 rounded-md">
                {error}
              </div>
            )}

            {/* Scan Button */}
            <button
              onClick={handleScan}
              disabled={!file || isScanning}
              className="w-full px-4 py-3 bg-emerald-600 text-white rounded-md font-medium hover:bg-emerald-700 transition disabled:bg-slate-300 disabled:cursor-not-allowed"
            >
              {isScanning ? 'Scanning...' : 'Scan Project'}
            </button>
          </div>
        ) : (
          <div className="space-y-6">
            {/* Results Card */}
            <div className="bg-white rounded-lg shadow-sm border border-slate-200 p-8">
              <div className="text-center mb-6">
                <div className="text-6xl font-bold text-emerald-600 mb-2">
                  {result.score}
                </div>
                <div className="text-slate-600">Integrity Score (0-100)</div>
              </div>

              {/* Flags */}
              {Object.entries(result.flags).some(([_, active]) => active) && (
                <div className="mb-6">
                  <h3 className="font-semibold text-slate-900 mb-3">Flags Detected</h3>
                  <div className="space-y-2">
                    {result.flags.additionality_concern && (
                      <div className="flex items-start gap-3 p-3 bg-yellow-50 border border-yellow-200 rounded-md">
                        <svg className="w-5 h-5 text-yellow-600 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                        </svg>
                        <div>
                          <div className="font-medium text-yellow-800">Additionality Concern</div>
                          <div className="text-sm text-yellow-700">Project may not demonstrate sufficient additionality</div>
                        </div>
                      </div>
                    )}
                    {result.flags.permanence_risk && (
                      <div className="flex items-start gap-3 p-3 bg-orange-50 border border-orange-200 rounded-md">
                        <svg className="w-5 h-5 text-orange-600 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                        </svg>
                        <div>
                          <div className="font-medium text-orange-800">Permanence Risk</div>
                          <div className="text-sm text-orange-700">Satellite data indicates potential permanence issues</div>
                        </div>
                      </div>
                    )}
                    {result.flags.greenwashing_risk && (
                      <div className="flex items-start gap-3 p-3 bg-red-50 border border-red-200 rounded-md">
                        <svg className="w-5 h-5 text-red-600 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                        </svg>
                        <div>
                          <div className="font-medium text-red-800">Greenwashing Risk</div>
                          <div className="text-sm text-red-700">Potential greenwashing concerns detected</div>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* Rationale */}
              <div className="mb-6">
                <h3 className="font-semibold text-slate-900 mb-2">Assessment Rationale</h3>
                <p className="text-slate-600 text-sm leading-relaxed">{result.rationale}</p>
              </div>

              {/* Metadata */}
              <div className="flex items-center justify-between text-sm text-slate-500 pt-4 border-t border-slate-200">
                <div>
                  Inference Mode: <span className="font-medium text-slate-700">{result.inference_mode.toUpperCase()}</span>
                </div>
                <div>
                  Model: <span className="font-medium text-slate-700">{result.model_version}</span>
                </div>
                <div>
                  Confidence: <span className="font-medium text-slate-700">{(result.confidence * 100).toFixed(0)}%</span>
                </div>
              </div>
            </div>

            {/* Actions */}
            <div className="flex gap-4">
              <button
                onClick={() => {
                  setResult(null);
                  setFile(null);
                }}
                className="flex-1 px-4 py-3 bg-slate-600 text-white rounded-md font-medium hover:bg-slate-700 transition"
              >
                Scan Another Project
              </button>
              <button
                className="flex-1 px-4 py-3 bg-emerald-600 text-white rounded-md font-medium hover:bg-emerald-700 transition"
              >
                Generate Full Report
              </button>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
