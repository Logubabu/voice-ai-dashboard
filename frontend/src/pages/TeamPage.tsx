import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Trash2, UserPlus } from "lucide-react";
import { teamApi } from "@/services/api";
import { extractApiError, formatDate } from "@/utils";
import { Badge, Button, Card, Input, PageHeader } from "@/components/ui";

export function TeamPage() {
  const qc = useQueryClient();
  const [email, setEmail] = useState("");
  const [role, setRole] = useState("user");
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const { data: members = [] } = useQuery({ queryKey: ["team-members"], queryFn: teamApi.members });

  const inviteMut = useMutation({
    mutationFn: () => teamApi.invite({ email, role }),
    onSuccess: () => {
      setEmail("");
      setError("");
      setMsg("Invitation created successfully.");
    },
    onError: (err) => {
      setMsg("");
      setError(extractApiError(err));
    },
  });

  const removeMut = useMutation({
    mutationFn: teamApi.removeMember,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["team-members"] }),
  });

  return (
    <div>
      <PageHeader
        title="Team Management"
        description="Manage organization members, RBAC roles, and team invitations."
      />

      <Card className="mb-6 p-5">
        <h2 className="mb-3 text-sm font-semibold">Invite Member</h2>
        {msg && <div className="mb-3 rounded-lg bg-success/15 px-3 py-2 text-xs text-success">{msg}</div>}
        {error && (
          <div className="mb-3 rounded-lg bg-destructive/15 px-3 py-2 text-xs text-destructive">
            {error}
          </div>
        )}
        <div className="flex flex-wrap gap-2">
          <Input
            type="email"
            className="max-w-xs"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="teammate@company.com"
          />
          <select
            value={role}
            onChange={(e) => setRole(e.target.value)}
            className="rounded-lg border border-border bg-background px-3 py-2 text-sm"
          >
            <option value="user">User</option>
            <option value="client">Client</option>
            <option value="admin">Admin</option>
          </select>
          <Button onClick={() => inviteMut.mutate()} disabled={!email.trim()}>
            <UserPlus className="h-4 w-4" /> Send Invite
          </Button>
        </div>
      </Card>

      <Card className="overflow-x-auto p-5">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-border text-xs text-muted-foreground">
            <tr>
              <th className="py-2 pr-4">Name</th>
              <th className="py-2 pr-4">Email</th>
              <th className="py-2 pr-4">Role</th>
              <th className="py-2 pr-4">Joined</th>
              <th className="py-2 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {members.map((m) => (
              <tr key={m.id}>
                <td className="py-3 pr-4 font-medium">{m.full_name}</td>
                <td className="py-3 pr-4 text-muted-foreground">{m.email}</td>
                <td className="py-3 pr-4">
                  <Badge tone="info">{m.role}</Badge>
                </td>
                <td className="py-3 pr-4 text-xs text-muted-foreground">{formatDate(m.joined_at)}</td>
                <td className="py-3 text-right">
                  <Button
                    size="sm"
                    variant="ghost"
                    className="text-destructive"
                    onClick={() => removeMut.mutate(m.id)}
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
}
