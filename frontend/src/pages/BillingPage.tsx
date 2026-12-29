import { useMutation, useQuery } from "@tanstack/react-query";
import { billingApi } from "@/services/api";
import { Badge, Button, Card, PageHeader } from "@/components/ui";

export function BillingPage() {
  const { data: plansData } = useQuery({ queryKey: ["billing-plans"], queryFn: billingApi.plans });
  const { data: sub } = useQuery({ queryKey: ["billing-sub"], queryFn: billingApi.subscription });
  const checkoutMut = useMutation({ mutationFn: billingApi.checkout });

  return (
    <div>
      <PageHeader
        title="Billing & Subscriptions"
        description="Optional payment gateway module (verified server-side with signed webhooks)."
      />
      {sub && (
        <Card className="mb-6 p-5">
          <div className="flex items-center justify-between">
            <div>
              <div className="text-xs text-muted-foreground">Current Plan</div>
              <div className="text-xl font-bold uppercase">{sub.plan_code}</div>
            </div>
            <Badge tone="success">{sub.status}</Badge>
          </div>
        </Card>
      )}
      <div className="grid gap-4 md:grid-cols-3">
        {(plansData?.plans || []).map((plan) => (
          <Card key={plan.code} className="p-5">
            <h3 className="text-base font-semibold">{plan.name}</h3>
            <div className="mt-2 text-2xl font-bold">
              {plan.currency} {(plan.amount_minor / 100).toLocaleString()}
            </div>
            <ul className="mt-3 space-y-1 text-xs text-muted-foreground">
              <li>{plan.monthly_minute_limit.toLocaleString()} voice minutes / month</li>
              <li>Up to {plan.max_agents} voice agents</li>
            </ul>
            <Button
              size="sm"
              className="mt-4 w-full"
              onClick={() => checkoutMut.mutate(plan.code)}
            >
              Select {plan.name}
            </Button>
          </Card>
        ))}
      </div>
    </div>
  );
}
