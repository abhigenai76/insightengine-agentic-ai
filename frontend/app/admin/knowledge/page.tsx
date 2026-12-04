'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { AppShell } from '@/components/AppShell';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import { PageHeader } from '@/components/ui/PageHeader';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { SectionHeader } from '@/components/ui/SectionHeader';
import { api } from '@/lib/api';
import { SourceItem, DocumentItem } from '@/lib/types';
import {
  Database, ArrowLeft, RefreshCw, ExternalLink, FileText, CheckCircle2,
} from 'lucide-react';

export default function AdminKnowledgePage() {
  const [sources, setSources] = useState<SourceItem[]>([]);
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [sourcesRes, docsRes] = await Promise.all([
        api.getKnowledgeSources(),
        api.getKnowledgeDocuments(),
      ]);
      setSources(sourcesRes);
      setDocuments(docsRes);
    } catch (err: any) {
      setError(err?.message || 'Failed to fetch knowledge catalog');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  return (
    <ProtectedRoute requireAdmin>
      <AppShell>
        <div className="space-y-6 max-w-6xl mx-auto">
          <PageHeader
            title="Knowledge Base Source Catalogue"
            subtitle="Catalogued enterprise sources, provenance classifications, and document ingestion status"
            actions={
              <div className="flex items-center gap-2">
                <Link
                  href="/admin"
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md border text-xs text-slate-300 hover:text-white transition-colors"
                  style={{
                    borderColor: 'var(--ie-border-subtle)',
                    background: 'var(--ie-bg-elevated)',
                  }}
                >
                  <ArrowLeft size={13} />
                  <span>Admin</span>
                </Link>
                <button
                  onClick={fetchData}
                  disabled={loading}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md border text-xs text-slate-300 hover:text-white transition-colors"
                  style={{
                    borderColor: 'var(--ie-border-subtle)',
                    background: 'var(--ie-bg-elevated)',
                  }}
                >
                  <RefreshCw size={13} className={loading ? 'animate-spin' : ''} />
                  <span>Refresh</span>
                </button>
              </div>
            }
          />

          {error && (
            <div className="p-3.5 rounded-md border border-red-500/30 bg-red-950/20 text-red-300 text-xs">
              {error}
            </div>
          )}

          {/* Catalogued Sources Table */}
          <div
            className="rounded-lg border overflow-hidden"
            style={{
              borderColor: 'var(--ie-border-subtle)',
              background: 'var(--ie-bg-surface)',
            }}
          >
            <div
              className="p-4 border-b flex items-center justify-between"
              style={{
                borderColor: 'var(--ie-border-subtle)',
                background: 'var(--ie-bg-elevated)',
              }}
            >
              <div className="flex items-center gap-2">
                <Database size={15} className="text-cyan-400" />
                <h3 className="text-xs font-semibold text-slate-200">
                  Registered Enterprise Data Sources ({sources.length})
                </h3>
              </div>
              <span className="text-[11px] font-mono text-slate-400">Live PostgreSQL Registry</span>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr
                    className="border-b text-[11px] text-slate-400 uppercase tracking-wider"
                    style={{ borderColor: 'var(--ie-border-subtle)' }}
                  >
                    <th className="p-3">Source Name</th>
                    <th className="p-3">Publisher</th>
                    <th className="p-3">Provenance</th>
                    <th className="p-3">Status</th>
                    <th className="p-3">Ingested</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/40">
                  {loading ? (
                    <tr>
                      <td colSpan={5} className="p-6 text-center text-slate-500 text-xs">
                        Loading live sources...
                      </td>
                    </tr>
                  ) : sources.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="p-6 text-center text-slate-500 text-xs">
                        No sources registered.
                      </td>
                    </tr>
                  ) : (
                    sources.map((src) => (
                      <tr key={src.source_id} className="hover:bg-slate-800/20 transition-colors">
                        <td className="p-3">
                          <div className="font-semibold text-slate-200">{src.source_name}</div>
                          {src.source_url && (
                            <a
                              href={src.source_url}
                              target="_blank"
                              rel="noreferrer"
                              className="text-[10px] text-cyan-400 hover:underline inline-flex items-center gap-1 mt-0.5 truncate max-w-xs"
                            >
                              <span>{src.source_url}</span>
                              <ExternalLink size={9} />
                            </a>
                          )}
                        </td>
                        <td className="p-3 text-slate-300">{src.publisher}</td>
                        <td className="p-3">
                          <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                            {src.provenance_class}
                          </span>
                        </td>
                        <td className="p-3">
                          <StatusBadge status={src.status} size="sm" />
                        </td>
                        <td className="p-3">
                          {src.actually_ingested ? (
                            <span className="text-emerald-400 flex items-center gap-1 text-[11px] font-medium">
                              <CheckCircle2 size={13} />
                              <span>Ingested</span>
                            </span>
                          ) : (
                            <span className="text-slate-500 text-[11px] font-mono">Pending Ingestion</span>
                          )}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {/* Ingested Documents Table */}
          <div
            className="rounded-lg border overflow-hidden"
            style={{
              borderColor: 'var(--ie-border-subtle)',
              background: 'var(--ie-bg-surface)',
            }}
          >
            <div
              className="p-4 border-b flex items-center justify-between"
              style={{
                borderColor: 'var(--ie-border-subtle)',
                background: 'var(--ie-bg-elevated)',
              }}
            >
              <div className="flex items-center gap-2">
                <FileText size={15} className="text-cyan-400" />
                <h3 className="text-xs font-semibold text-slate-200">
                  Ingested Source Documents ({documents.length})
                </h3>
              </div>
              <span className="text-[11px] font-mono text-slate-400">Live PostgreSQL Document Store</span>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr
                    className="border-b text-[11px] text-slate-400 uppercase tracking-wider"
                    style={{ borderColor: 'var(--ie-border-subtle)' }}
                  >
                    <th className="p-3">Title</th>
                    <th className="p-3">Pages</th>
                    <th className="p-3">Chunks</th>
                    <th className="p-3">Domain</th>
                    <th className="p-3">SHA-256 Checksum</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/40">
                  {loading ? (
                    <tr>
                      <td colSpan={5} className="p-6 text-center text-slate-500 text-xs">
                        Loading documents...
                      </td>
                    </tr>
                  ) : documents.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="p-6 text-center text-slate-500 text-xs">
                        No documents ingested.
                      </td>
                    </tr>
                  ) : (
                    documents.map((doc) => (
                      <tr key={doc.document_id} className="hover:bg-slate-800/20 transition-colors">
                        <td className="p-3 font-semibold text-slate-200">{doc.title}</td>
                        <td className="p-3 text-slate-300 font-mono">{doc.page_count}</td>
                        <td className="p-3 text-cyan-400 font-mono font-medium">{doc.chunk_count.toLocaleString()}</td>
                        <td className="p-3 text-slate-300">{doc.domain}</td>
                        <td className="p-3 font-mono text-[10px] text-slate-500 truncate max-w-xs select-all">
                          {doc.raw_file_sha256 || '—'}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </AppShell>
    </ProtectedRoute>
  );
}
