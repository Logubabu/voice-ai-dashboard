import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Link, useNavigate } from "react-router-dom";
import { z } from "zod";
import { authApi } from "@/services/api";
import { useAuthStore } from "@/stores/authStore";
import { extractApiError } from "@/utils";
import { Button, Card, Input } from "@/components/ui";

const loginSchema = z.object({
  email: z.string().email("Enter a valid email"),
  password: z.string().min(1, "Password is required"),
});

const registerSchema = z.object({
  full_name: z.string().min(2, "Name must be at least 2 characters"),
  organization_name: z.string().min(2, "Organization name required"),
  email: z.string().email("Enter a valid email"),
  password: z.string().min(8, "Minimum 8 characters"),
});

type LoginValues = z.infer<typeof loginSchema>;
type RegisterValues = z.infer<typeof registerSchema>;

export function LoginPage() {
  const [error, setError] = useState("");
  const setSession = useAuthStore((s) => s.setSession);
  const navigate = useNavigate();
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginValues>({ resolver: zodResolver(loginSchema) });

  const onSubmit = async (values: LoginValues) => {
    setError("");
    try {
      const res = await authApi.login(values);
      setSession(res);
      navigate("/");
    } catch (err) {
      setError(extractApiError(err, "Login failed."));
    }
  };

  return (
    <Card className="p-6">
      <h2 className="mb-1 text-lg font-semibold">Sign in</h2>
      <p className="mb-5 text-sm text-muted-foreground">Access your voice AI workspace</p>
      {error && (
        <div className="mb-4 rounded-lg bg-destructive/15 px-3 py-2 text-xs text-destructive">
          {error}
        </div>
      )}
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
        <div>
          <label className="mb-1 block text-xs font-medium">Email</label>
          <Input type="email" placeholder="you@company.com" {...register("email")} />
          {errors.email && <p className="mt-1 text-xs text-destructive">{errors.email.message}</p>}
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium">Password</label>
          <Input type="password" placeholder="••••••••" {...register("password")} />
          {errors.password && (
            <p className="mt-1 text-xs text-destructive">{errors.password.message}</p>
          )}
        </div>
        <Button type="submit" className="w-full" disabled={isSubmitting}>
          {isSubmitting ? "Signing in..." : "Sign in"}
        </Button>
      </form>
      <p className="mt-5 text-center text-xs text-muted-foreground">
        Don&apos;t have an account?{" "}
        <Link to="/register" className="font-medium text-primary hover:underline">
          Create organization
        </Link>
      </p>
    </Card>
  );
}

export function RegisterPage() {
  const [error, setError] = useState("");
  const setSession = useAuthStore((s) => s.setSession);
  const navigate = useNavigate();
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterValues>({ resolver: zodResolver(registerSchema) });

  const onSubmit = async (values: RegisterValues) => {
    setError("");
    try {
      const res = await authApi.register(values);
      setSession(res);
      navigate("/");
    } catch (err) {
      setError(extractApiError(err, "Registration failed."));
    }
  };

  return (
    <Card className="p-6">
      <h2 className="mb-1 text-lg font-semibold">Create account</h2>
      <p className="mb-5 text-sm text-muted-foreground">Start in free open-source mode</p>
      {error && (
        <div className="mb-4 rounded-lg bg-destructive/15 px-3 py-2 text-xs text-destructive">
          {error}
        </div>
      )}
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
        <div>
          <label className="mb-1 block text-xs font-medium">Full Name</label>
          <Input placeholder="Jane Doe" {...register("full_name")} />
          {errors.full_name && (
            <p className="mt-1 text-xs text-destructive">{errors.full_name.message}</p>
          )}
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium">Organization Name</label>
          <Input placeholder="UNIQ MIND TECH" {...register("organization_name")} />
          {errors.organization_name && (
            <p className="mt-1 text-xs text-destructive">{errors.organization_name.message}</p>
          )}
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium">Email</label>
          <Input type="email" placeholder="you@company.com" {...register("email")} />
          {errors.email && <p className="mt-1 text-xs text-destructive">{errors.email.message}</p>}
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium">Password</label>
          <Input type="password" placeholder="Minimum 8 characters" {...register("password")} />
          {errors.password && (
            <p className="mt-1 text-xs text-destructive">{errors.password.message}</p>
          )}
        </div>
        <Button type="submit" className="w-full" disabled={isSubmitting}>
          {isSubmitting ? "Creating workspace..." : "Create workspace"}
        </Button>
      </form>
      <p className="mt-5 text-center text-xs text-muted-foreground">
        Already registered?{" "}
        <Link to="/login" className="font-medium text-primary hover:underline">
          Sign in
        </Link>
      </p>
    </Card>
  );
}
