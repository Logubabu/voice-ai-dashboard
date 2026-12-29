import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Copy, KeyRound, Trash2 } from "lucide-react";
import { apiKeyApi } from "@/services/api";
import { extractApiError, formatDate } from "@/utils";
import { Badge, Button, Card, Input, PageHeader } from "@/components/ui";

export function ApiKeysPage() {
  const qc = useQueryClient();
  const [name, setName] = useState("");
  const [newKeySecret, setNewKeySecret] = useState<string | null>(null);
  const [error, setError] = useState("");

  const { data: keys = [] } = useQuery({ queryKey: ["api-keys"], queryFn: apiKeyApi.list });

  const createMut = useMutation({
    mutationFn: () => apiKeyApi.create({ name }),
    onSuccess: (created) => {
      setNewKeySecret(created.api_key || null);
      setName("");
      setError("");
      qc.invalidateQueries({ queryKey: ["api-keys"] });
    },
    onError: (err) => setError(extractApiError(err)),
  });

  const revokeMut = useMutation({
    mutationFn: apiKeyApi.revoke,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["api-keys"] }),
  });

  return (
    <div>
      <PageHeader
        title="API Keys"
        description="Generate prefix-indexed SHA-256 keys for programmatic REST & voice integration."
      />

      {error && (
        <div className="mb-4 rounded-lg bg-destructive/15 px-3 py-2 text-xs text-destructive">
          {error}
        </div>
      )}

      {newKeySecret && (
        <Card className="mb-6 border-primary bg-primary/10 p-4">
          <div className="mb-2 text-xs font-semibold text-primary">
            Copy this API key now — it will not be displayed again.
          </div>
          <div className="flex items-center gap-2">
            <code className="flex-1 truncate rounded bg-background px-3 py-2 text-xs">
              {newKeySecret}
            </code>
            <Button
              size="sm"
              variant="outline"
              onClick={() => void navigator.clipboard.writeText(newKeySecret)}
            >
              <Copy className="h-3.5 w-3.5" /> Copy
            </Button>
          </div>
        </Card>
      )}

      <Card className="mb-6 p-5">
        <div className="flex flex-wrap gap-2">
          <Input
            className="max-w-sm"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Key label (e.g. Production Backend)"
          />
          <Button onClick={() => createMut.mutate()} disabled={!name.trim()}>
            <KeyRound className="h-4 w-4" /> Create API Key
          </Button>
        </div>
      </Card>

      <Card className="overflow-x-auto p-5">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-border text-xs text-muted-foreground">
            <tr>
              <th className="py-2 pr-4">Name</th>
              <th className="py-2 pr-4">Prefix</th>
              <th className="py-2 pr-4">Usage</th>
              <th className="py-2 pr-4">Status</th>
              <th className="py-2 pr-4">Created</th>
              <th className="py-2 text-right">Revoke</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {keys.map((k) => (
              <tr key={k.id}>
                <td className="py-3 pr-4 font-medium">{k.name}</td>
                <td className="py-3 pr-4 font-mono text-xs">{k.key_prefix}...</td>
                <td className="py-3 pr-4">{k.usage_count}</td>
                <td className="py-3 pr-4">
                  <Badge tone={k.revoked_at ? "destructive" : "success"}>
                    {k.revoked_at ? "Revoked" : "Active"}
                  </Badge>
                </td>
                <td className="py-3 pr-4 text-xs text-muted-foreground">{formatDate(k.created_at)}</td>
                <td className="py-3 text-right">
                  {!k.revoked_at && (
                    <Button
                      size="sm"
                      variant="ghost"
                      className="text-destructive"
                      onClick={() => revokeMut.mutate(k.id)}
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </Button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
}
