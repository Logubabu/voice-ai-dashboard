import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bot, Plus, Search, ShieldCheck, UserCheck, UserX } from "lucide-react";
import { agentApi, userApi } from "@/services/api";
import type { AdminUserItem } from "@/types";
import { extractApiError, formatDate } from "@/utils";
import { Badge, Button, Card, EmptyState, Input, PageHeader } from "@/components/ui";

export function UsersPage() {
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [roleFilter, setRoleFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState<"" | "active" | "inactive">("");
  const [selectedUser, setSelectedUser] = useState<AdminUserItem | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [newRole, setNewRole] = useState("user");
  const [assignedAgentIds, setAssignedAgentIds] = useState<string[]>([]);
  const [agentSavedMsg, setAgentSavedMsg] = useState("");
  const [error, setError] = useState("");

  const { data: rawAgents = [] } = useQuery({
    queryKey: ["agents"],
    queryFn: agentApi.list,
  });
  const allAgents = rawAgents.filter((ag) => ag.is_active);

  const { data: userAgentData } = useQuery({
    queryKey: ["user-agents", selectedUser?.id],
    queryFn: () => userApi.getAgents(selectedUser!.id),
    enabled: Boolean(selectedUser?.id),
  });

  useEffect(() => {
    setAssignedAgentIds(userAgentData?.agent_ids ?? []);
    setAgentSavedMsg("");
  }, [userAgentData, selectedUser?.id]);

  const assignAgentsMut = useMutation({
    mutationFn: ({ userId, agentIds }: { userId: string; agentIds: string[] }) =>
      userApi.setAgents(userId, agentIds),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["user-agents", selectedUser?.id] });
      setAgentSavedMsg("Voice agents updated.");
      setError("");
    },
    onError: (err) => setError(extractApiError(err, "Unable to assign voice agents.")),
  });

  const toggleAgentId = (agentId: string) => {
    setAgentSavedMsg("");
    setAssignedAgentIds((prev) =>
      prev.includes(agentId) ? prev.filter((id) => id !== agentId) : [...prev, agentId]
    );
  };

  const { data: users = [], isLoading, isError } = useQuery({
    queryKey: ["admin-users", search, roleFilter, statusFilter],
    queryFn: () =>
      userApi.list({
        search: search.trim() || undefined,
        role: roleFilter || undefined,
        is_active:
          statusFilter === "" ? undefined : statusFilter === "active",
      }),
  });

  const createMut = useMutation({
    mutationFn: () =>
      userApi.create({ full_name: fullName, email, password, role: newRole }),
    onSuccess: (created) => {
      qc.invalidateQueries({ queryKey: ["admin-users"] });
      setShowCreate(false);
      setFullName("");
      setEmail("");
      setPassword("");
      setNewRole("user");
      setSelectedUser(created);
      setError("");
    },
    onError: (err) => setError(extractApiError(err, "Failed to create user.")),
  });

  const statusMut = useMutation({
    mutationFn: ({ userId, isActive }: { userId: string; isActive: boolean }) =>
      userApi.setStatus(userId, isActive),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin-users"] });
      setError("");
    },
    onError: (err) => setError(extractApiError(err, "Unable to update status.")),
  });

  const roleMut = useMutation({
    mutationFn: ({ userId, role }: { userId: string; role: string }) =>
      userApi.setRole(userId, role),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin-users"] });
      setError("");
    },
    onError: (err) => setError(extractApiError(err, "Unable to update role.")),
  });

  return (
    <div>
      <PageHeader
        title="Users"
        description="Inspect all users, roles, verification status, active sessions, and login activity."
        actions={
          <Button onClick={() => setShowCreate((v) => !v)}>
            <Plus className="h-4 w-4" /> {showCreate ? "Close" : "Create User"}
          </Button>
        }
      />

      {error && (
        <div className="mb-4 rounded-lg bg-destructive/15 px-3 py-2 text-xs text-destructive">
          {error}
        </div>
      )}

      {showCreate && (
        <Card className="mb-6 p-5">
          <h2 className="mb-4 text-sm font-semibold">Create New User</h2>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <Input
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Full name"
            />
            <Input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="user@company.com"
            />
            <Input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Password (min 8 chars)"
            />
            <select
              value={newRole}
              onChange={(e) => setNewRole(e.target.value)}
              className="rounded-lg border border-border bg-background px-3 py-2 text-sm"
            >
              <option value="user">User</option>
              <option value="client">Client</option>
              <option value="admin">Admin</option>
            </select>
          </div>
          <div className="mt-4 flex justify-end gap-2">
            <Button variant="outline" size="sm" onClick={() => setShowCreate(false)}>
              Cancel
            </Button>
            <Button
              size="sm"
              disabled={!fullName.trim() || !email.trim() || password.length < 8 || createMut.isPending}
              onClick={() => createMut.mutate()}
            >
              {createMut.isPending ? "Creating..." : "Create User"}
            </Button>
          </div>
        </Card>
      )}

      <Card className="mb-6 p-4">
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative min-w-[220px] flex-1">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
            <Input
              className="pl-9"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by name or email..."
            />
          </div>
          <select
            value={roleFilter}
            onChange={(e) => setRoleFilter(e.target.value)}
            className="rounded-lg border border-border bg-background px-3 py-2 text-sm"
          >
            <option value="">All roles</option>
            <option value="super_admin">Super Admin</option>
            <option value="admin">Admin</option>
            <option value="client">Client</option>
            <option value="user">User</option>
          </select>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as "" | "active" | "inactive")}
            className="rounded-lg border border-border bg-background px-3 py-2 text-sm"
          >
            <option value="">All statuses</option>
            <option value="active">Active</option>
            <option value="inactive">Inactive</option>
          </select>
        </div>
      </Card>

      {isLoading ? (
        <div className="text-sm text-muted-foreground">Loading users...</div>
      ) : isError ? (
        <EmptyState
          title="Unable to load users"
          description="Admin permissions are required to view the organization users directory."
        />
      ) : users.length === 0 ? (
        <EmptyState
          title="No matching users"
          description="Try clearing your filters or create a new user above."
        />
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          <Card className="overflow-x-auto p-4 lg:col-span-2">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-border text-xs text-muted-foreground">
                <tr>
                  <th className="py-2 pr-3">User</th>
                  <th className="py-2 pr-3">Organization</th>
                  <th className="py-2 pr-3">Role</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2 pr-3">Sessions</th>
                  <th className="py-2 pr-3">Last Login</th>
                  <th className="py-2 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {users.map((u) => (
                  <tr
                    key={u.id}
                    onClick={() => setSelectedUser(u)}
                    className={`cursor-pointer transition hover:bg-secondary/60 ${
                      selectedUser?.id === u.id ? "bg-primary/10" : ""
                    }`}
                  >
                    <td className="py-3 pr-3">
                      <div className="font-medium">{u.full_name}</div>
                      <div className="text-xs text-muted-foreground">{u.email}</div>
                    </td>
                    <td className="py-3 pr-3 text-xs">{u.organization_name || "—"}</td>
                    <td className="py-3 pr-3" onClick={(e) => e.stopPropagation()}>
                      <select
                        value={u.role}
                        onChange={(e) => roleMut.mutate({ userId: u.id, role: e.target.value })}
                        className="rounded border border-border bg-background px-2 py-1 text-xs"
                      >
                        <option value="user">user</option>
                        <option value="client">client</option>
                        <option value="admin">admin</option>
                        {u.role === "super_admin" && <option value="super_admin">super_admin</option>}
                      </select>
                    </td>
                    <td className="py-3 pr-3">
                      <Badge tone={u.is_active ? "success" : "destructive"}>
                        {u.is_active ? "Active" : "Inactive"}
                      </Badge>
                    </td>
                    <td className="py-3 pr-3 font-mono text-xs">{u.sessions_count}</td>
                    <td className="py-3 pr-3 text-xs text-muted-foreground">
                      {formatDate(u.last_login_at)}
                    </td>
                    <td className="py-3 text-right" onClick={(e) => e.stopPropagation()}>
                      <Button
                        size="sm"
                        variant={u.is_active ? "outline" : "primary"}
                        onClick={() =>
                          statusMut.mutate({ userId: u.id, isActive: !u.is_active })
                        }
                      >
                        {u.is_active ? (
                          <>
                            <UserX className="h-3.5 w-3.5" /> Disable
                          </>
                        ) : (
                          <>
                            <UserCheck className="h-3.5 w-3.5" /> Enable
                          </>
                        )}
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>

          <Card className="p-5">
            <h2 className="mb-4 flex items-center gap-2 text-sm font-semibold">
              <ShieldCheck className="h-4 w-4 text-primary" /> User Details
            </h2>
            {!selectedUser ? (
              <p className="text-xs text-muted-foreground">
                Select any user row to inspect full account metadata.
              </p>
            ) : (
              <dl className="space-y-2.5 text-xs">
                <div className="flex justify-between gap-2 border-b border-border pb-2">
                  <dt className="text-muted-foreground">User ID</dt>
                  <dd className="truncate font-mono">{selectedUser.id}</dd>
                </div>
                <div className="flex justify-between gap-2 border-b border-border pb-2">
                  <dt className="text-muted-foreground">Full Name</dt>
                  <dd className="font-medium">{selectedUser.full_name}</dd>
                </div>
                <div className="flex justify-between gap-2 border-b border-border pb-2">
                  <dt className="text-muted-foreground">Email</dt>
                  <dd>{selectedUser.email}</dd>
                </div>
                <div className="flex justify-between gap-2 border-b border-border pb-2">
                  <dt className="text-muted-foreground">Organization</dt>
                  <dd>{selectedUser.organization_name || "—"}</dd>
                </div>
                <div className="flex justify-between gap-2 border-b border-border pb-2">
                  <dt className="text-muted-foreground">Organization ID</dt>
                  <dd className="truncate font-mono">{selectedUser.organization_id || "—"}</dd>
                </div>
                <div className="flex justify-between gap-2 border-b border-border pb-2">
                  <dt className="text-muted-foreground">Role</dt>
                  <dd>
                    <Badge tone="info">{selectedUser.role}</Badge>
                  </dd>
                </div>
                <div className="flex justify-between gap-2 border-b border-border pb-2">
                  <dt className="text-muted-foreground">Email Verified</dt>
                  <dd>{selectedUser.is_email_verified ? "Yes" : "Pending"}</dd>
                </div>
                <div className="flex justify-between gap-2 border-b border-border pb-2">
                  <dt className="text-muted-foreground">Active Sessions</dt>
                  <dd className="font-mono">{selectedUser.sessions_count}</dd>
                </div>
                <div className="flex justify-between gap-2 border-b border-border pb-2">
                  <dt className="text-muted-foreground">Last Login</dt>
                  <dd>{formatDate(selectedUser.last_login_at)}</dd>
                </div>
                <div className="flex justify-between gap-2 border-b border-border pb-2">
                  <dt className="text-muted-foreground">Created At</dt>
                  <dd>{formatDate(selectedUser.created_at)}</dd>
                </div>
                <div className="flex justify-between gap-2">
                  <dt className="text-muted-foreground">Updated At</dt>
                  <dd>{formatDate(selectedUser.updated_at)}</dd>
                </div>
                <div className="border-t border-border pt-3">
                  <div className="mb-2 flex items-center gap-1.5 font-semibold">
                    <Bot className="h-3.5 w-3.5 text-primary" /> Assigned Voice Agents
                  </div>
                  {allAgents.length === 0 ? (
                    <p className="text-muted-foreground">No voice agents available.</p>
                  ) : (
                    <div className="space-y-1.5">
                      {allAgents.map((ag) => (
                        <label key={ag.id} className="flex items-center gap-2">
                          <input
                            type="checkbox"
                            checked={assignedAgentIds.includes(ag.id)}
                            onChange={() => toggleAgentId(ag.id)}
                          />
                          <span>{ag.name}</span>
                        </label>
                      ))}
                      <div className="pt-2 flex items-center gap-2">
                        <Button
                          size="sm"
                          disabled={assignAgentsMut.isPending}
                          onClick={() =>
                            assignAgentsMut.mutate({
                              userId: selectedUser.id,
                              agentIds: assignedAgentIds,
                            })
                          }
                        >
                          {assignAgentsMut.isPending ? "Saving..." : "Save Agents"}
                        </Button>
                        {agentSavedMsg && (
                          <span className="text-emerald-500">{agentSavedMsg}</span>
                        )}
                      </div>
                    </div>
                  )}
                </div>
              </dl>
            )}
          </Card>
        </div>
      )}
    </div>
  );
}
