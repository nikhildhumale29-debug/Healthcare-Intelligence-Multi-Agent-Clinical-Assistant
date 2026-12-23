import { zodResolver } from "@hookform/resolvers/zod";
import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useNavigate } from "react-router";
import { z } from "zod";
import { api, homeFor, type User } from "./api";

const schema = z.object({
  email: z.email("Enter a valid email"),
  password: z.string().min(1, "Enter your password"),
});

type Form = z.infer<typeof schema>;

export function Login() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [error, setError] = useState("");
  const { register, handleSubmit, formState } = useForm<Form>({ resolver: zodResolver(schema) });

  const submit = handleSubmit(async (values) => {
    setError("");
    try {
      const user = await api<User>("/auth/login", values);
      queryClient.clear();
      navigate(homeFor(user), { replace: true });
    } catch (e) {
      setError((e as Error).message);
    }
  });

  return (
    <form className="card login" onSubmit={submit} noValidate>
      <h1>Healthcare Assistant</h1>
      <label>
        Email
        <input type="email" autoComplete="username" {...register("email")} />
      </label>
      <p className="error">{formState.errors.email?.message}</p>
      <label>
        Password
        <input type="password" autoComplete="current-password" {...register("password")} />
      </label>
      <p className="error">{formState.errors.password?.message || error}</p>
      <button disabled={formState.isSubmitting}>Log in</button>
      <p><Link to="/forgot-password">Forgot password?</Link></p>
    </form>
  );
}
