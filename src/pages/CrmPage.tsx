import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarCheck, Check, Pencil, Users, X } from "lucide-react";
import { http } from "@/services/api";

interface CrmContact {
  id: string;
  full_name: string;
  email: string | null;
  phone: string | null;
  crm_provider: string;
  lead_status: string;
}

interface Appointment {
  id: string;
  title: string;
  start_time: string;
  end_time: string;
  status: string;
  timezone: string;
}

export function CrmPage() {
  const qc = useQueryClient();
  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");

  const [editingId, setEditingId] = useState<string | null>(null);
  const [editName, setEditName] = useState("");
  const [editPhone, setEditPhone] = useState("");
  const [editLeadStatus, setEditLeadStatus] = useState("new");

  const { data: contacts = [] } = useQuery({
    queryKey: ["crm-contacts"],
    queryFn: async () => (await http.get<CrmContact[]>("/crm/contacts")).data,
  });

  const { data: appointments = [] } = useQuery({
    queryKey: ["appointments"],
    queryFn: async () => (await http.get<Appointment[]>("/appointments/")).data,
  });

  const addContact = useMutation({
    mutationFn: async () =>
      (await http.post("/crm/contacts", { full_name: fullName, phone })).data,
    onSuccess: () => {
      setFullName("");
      setPhone("");
      void qc.invalidateQueries({ queryKey: ["crm-contacts"] });
    },
  });

  const editContact = useMutation({
    mutationFn: async (c: { id: string; full_name: string; phone: string; lead_status: string }) =>
      (
        await http.patch(`/crm/contacts/${c.id}`, {
          full_name: c.full_name,
          phone: c.phone,
          lead_status: c.lead_status,
        })
      ).data,
    onSuccess: () => {
      setEditingId(null);
      void qc.invalidateQueries({ queryKey: ["crm-contacts"] });
    },
  });

  const cancelAppointment = useMutation({
    mutationFn: async (id: string) => (await http.post(`/appointments/${id}/cancel`)).data,
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["appointments"] }),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">CRM & Appointment Booking</h1>
        <p className="text-sm text-muted-foreground">
          Synchronize contacts (Twenty CRM, SuiteCRM, EspoCRM, Local) and manage scheduled
          appointments.
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-xl border border-border bg-card p-4">
          <h2 className="mb-3 flex items-center gap-2 text-sm font-medium">
            <Users className="h-4 w-4 text-primary" /> CRM Contacts ({contacts.length})
          </h2>
          <div className="mb-3 flex gap-2">
            <input
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Full name"
              className="rounded-lg border border-border bg-background px-3 py-1.5 text-sm"
            />
            <input
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              placeholder="Phone"
              className="rounded-lg border border-border bg-background px-3 py-1.5 text-sm"
            />
            <button
              type="button"
              disabled={!fullName.trim()}
              onClick={() => addContact.mutate()}
              className="rounded-lg bg-primary px-3 py-1.5 text-sm text-primary-foreground disabled:opacity-50"
            >
              Add
            </button>
          </div>
          <div className="space-y-2 text-sm">
            {contacts.map((c) => (
              <div key={c.id} className="rounded-lg border border-border p-2.5">
                {editingId === c.id ? (
                  <div className="flex flex-wrap items-center gap-2">
                    <input
                      value={editName}
                      onChange={(e) => setEditName(e.target.value)}
                      className="rounded border border-border bg-background px-2 py-1 text-sm"
                    />
                    <input
                      value={editPhone}
                      onChange={(e) => setEditPhone(e.target.value)}
                      className="rounded border border-border bg-background px-2 py-1 text-sm"
                    />
                    <select
                      value={editLeadStatus}
                      onChange={(e) => setEditLeadStatus(e.target.value)}
                      className="rounded border border-border bg-background px-2 py-1 text-xs"
                    >
                      <option value="new">new</option>
                      <option value="qualified">qualified</option>
                      <option value="converted">converted</option>
                      <option value="lost">lost</option>
                    </select>
                    <button
                      type="button"
                      onClick={() =>
                        editContact.mutate({
                          id: c.id,
                          full_name: editName,
                          phone: editPhone,
                          lead_status: editLeadStatus,
                        })
                      }
                      className="rounded bg-primary p-1 text-primary-foreground"
                      aria-label="Save contact"
                    >
                      <Check className="h-3.5 w-3.5" />
                    </button>
                    <button
                      type="button"
                      onClick={() => setEditingId(null)}
                      className="rounded border border-border p-1"
                      aria-label="Cancel edit"
                    >
                      <X className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ) : (
                  <div className="flex items-center justify-between">
                    <div>
                      <div className="font-medium">{c.full_name}</div>
                      <div className="text-xs text-muted-foreground">
                        {c.phone || c.email || "No contact info"} · {c.crm_provider}
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="rounded bg-muted px-2 py-0.5 text-xs">{c.lead_status}</span>
                      <button
                        type="button"
                        onClick={() => {
                          setEditingId(c.id);
                          setEditName(c.full_name);
                          setEditPhone(c.phone || "");
                          setEditLeadStatus(c.lead_status);
                        }}
                        className="rounded border border-border p-1 hover:bg-muted"
                        aria-label={`Edit ${c.full_name}`}
                      >
                        <Pencil className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl border border-border bg-card p-4">
          <h2 className="mb-3 flex items-center gap-2 text-sm font-medium">
            <CalendarCheck className="h-4 w-4 text-primary" /> Appointments ({appointments.length})
          </h2>
          <div className="space-y-2 text-sm">
            {appointments.length === 0 ? (
              <p className="text-muted-foreground">No appointments scheduled.</p>
            ) : (
              appointments.map((a) => (
                <div
                  key={a.id}
                  className="flex items-center justify-between rounded-lg border border-border p-2.5"
                >
                  <div>
                    <div className="font-medium">{a.title}</div>
                    <div className="text-xs text-muted-foreground">
                      {new Date(a.start_time).toLocaleString()} ({a.timezone})
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="rounded bg-muted px-2 py-0.5 text-xs">{a.status}</span>
                    {a.status !== "cancelled" && (
                      <button
                        type="button"
                        onClick={() => cancelAppointment.mutate(a.id)}
                        className="rounded border border-border px-2 py-0.5 text-xs hover:bg-muted"
                      >
                        Cancel
                      </button>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
