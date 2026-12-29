import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, RefreshCw, Search, Trash2, Upload } from "lucide-react";
import { kbApi } from "@/services/api";
import type { SearchCitation } from "@/types";
import { extractApiError, formatBytes } from "@/utils";
import { Badge, Button, Card, EmptyState, Input, PageHeader } from "@/components/ui";

export function KnowledgeBasePage() {
  const qc = useQueryClient();
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [selectedKbId, setSelectedKbId] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [citations, setCitations] = useState<SearchCitation[]>([]);
  const [error, setError] = useState("");

  const { data: kbs = [] } = useQuery({ queryKey: ["kbs"], queryFn: kbApi.list });
  const activeKbId = selectedKbId || kbs[0]?.id || null;

  const { data: docs = [] } = useQuery({
    queryKey: ["kb-docs", activeKbId],
    queryFn: () => kbApi.listDocuments(activeKbId!),
    enabled: Boolean(activeKbId),
  });

  const createKbMut = useMutation({
    mutationFn: () => kbApi.create({ name, description }),
    onSuccess: (created) => {
      qc.invalidateQueries({ queryKey: ["kbs"] });
      setSelectedKbId(created.id);
      setName("");
      setDescription("");
      setError("");
    },
    onError: (err) => setError(extractApiError(err)),
  });

  const uploadMut = useMutation({
    mutationFn: (file: File) => kbApi.uploadDocument(activeKbId!, file),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["kb-docs", activeKbId] });
      qc.invalidateQueries({ queryKey: ["kbs"] });
      setError("");
    },
    onError: (err) => setError(extractApiError(err)),
  });

  const runSearch = async () => {
    if (!activeKbId || !query.trim()) return;
    setError("");
    try {
      const hits = await kbApi.search(activeKbId, query);
      setCitations(hits);
    } catch (err) {
      setError(extractApiError(err));
    }
  };

  return (
    <div>
      <PageHeader
        title="Knowledge Base & RAG"
        description="Upload PDF, DOCX, TXT, CSV, XLSX, JSON, Markdown, or HTML documents with local embeddings and Qdrant support."
      />

      {error && (
        <div className="mb-4 rounded-lg bg-destructive/15 px-3 py-2 text-xs text-destructive">
          {error}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="p-5">
          <h2 className="mb-3 text-sm font-semibold">Knowledge Bases</h2>
          <div className="mb-4 space-y-2">
            <Input value={name} onChange={(e) => setName(e.target.value)} placeholder="New KB name" />
            <Input
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Optional description"
            />
            <Button
              size="sm"
              className="w-full"
              disabled={!name.trim() || createKbMut.isPending}
              onClick={() => createKbMut.mutate()}
            >
              <Plus className="h-4 w-4" /> Create Knowledge Base
            </Button>
          </div>

          <div className="space-y-2">
            {kbs.map((kb) => (
              <button
                key={kb.id}
                onClick={() => setSelectedKbId(kb.id)}
                className={`w-full rounded-lg border px-3 py-2 text-left text-sm transition ${
                  activeKbId === kb.id
                    ? "border-primary bg-primary/10"
                    : "border-border hover:bg-secondary"
                }`}
              >
                <div className="font-medium">{kb.name}</div>
                <div className="text-xs text-muted-foreground">{kb.document_count} documents</div>
              </button>
            ))}
          </div>
        </Card>

        <div className="space-y-6 lg:col-span-2">
          {!activeKbId ? (
            <EmptyState
              title="Create a Knowledge Base"
              description="Start by creating a tenant-scoped knowledge base to ingest documents."
            />
          ) : (
            <>
              <Card className="p-5">
                <div className="mb-4 flex items-center justify-between gap-2">
                  <h2 className="text-sm font-semibold">Documents</h2>
                  <label className="cursor-pointer">
                    <input
                      type="file"
                      className="hidden"
                      accept=".pdf,.docx,.txt,.csv,.xlsx,.json,.md,.html"
                      onChange={(e) => {
                        const file = e.target.files?.[0];
                        if (file) uploadMut.mutate(file);
                        e.target.value = "";
                      }}
                    />
                    <span className="inline-flex items-center gap-2 rounded-lg bg-primary px-3 py-1.5 text-xs font-medium text-primary-foreground hover:opacity-90">
                      <Upload className="h-3.5 w-3.5" /> Upload Document
                    </span>
                  </label>
                </div>

                {docs.length === 0 ? (
                  <p className="text-sm text-muted-foreground">No documents uploaded yet.</p>
                ) : (
                  <div className="space-y-2">
                    {docs.map((doc) => (
                      <div
                        key={doc.id}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-border p-3 text-sm"
                      >
                        <div>
                          <div className="font-medium">{doc.filename}</div>
                          <div className="text-xs text-muted-foreground">
                            {formatBytes(doc.file_size_bytes)} · {doc.chunk_count} chunks
                          </div>
                        </div>
                        <div className="flex items-center gap-2">
                          <Badge
                            tone={
                              doc.status === "ready"
                                ? "success"
                                : doc.status === "failed"
                                  ? "destructive"
                                  : "warning"
                            }
                          >
                            {doc.status}
                          </Badge>
                          <Button
                            size="sm"
                            variant="ghost"
                            onClick={async () => {
                              await kbApi.reprocessDocument(activeKbId, doc.id);
                              qc.invalidateQueries({ queryKey: ["kb-docs", activeKbId] });
                            }}
                            aria-label="Reprocess"
                          >
                            <RefreshCw className="h-3.5 w-3.5" />
                          </Button>
                          <Button
                            size="sm"
                            variant="ghost"
                            className="text-destructive"
                            onClick={async () => {
                              await kbApi.deleteDocument(activeKbId, doc.id);
                              qc.invalidateQueries({ queryKey: ["kb-docs", activeKbId] });
                              qc.invalidateQueries({ queryKey: ["kbs"] });
                            }}
                            aria-label="Delete"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </Button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </Card>

              <Card className="p-5">
                <h2 className="mb-3 text-sm font-semibold">Semantic Retrieval Test</h2>
                <div className="mb-4 flex gap-2">
                  <Input
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    onKeyDown={(e) => e.key === "Enter" && void runSearch()}
                    placeholder="Ask a question to inspect retrieved citations..."
                  />
                  <Button onClick={() => void runSearch()}>
                    <Search className="h-4 w-4" /> Search
                  </Button>
                </div>
                <div className="space-y-3">
                  {citations.map((c) => (
                    <div key={c.chunk_id} className="rounded-lg border border-border p-3 text-xs">
                      <div className="mb-1 flex justify-between font-semibold">
                        <span>{c.filename}</span>
                        <span className="text-primary">score {c.score.toFixed(3)}</span>
                      </div>
                      <p className="text-muted-foreground">{c.content}</p>
                    </div>
                  ))}
                </div>
              </Card>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
