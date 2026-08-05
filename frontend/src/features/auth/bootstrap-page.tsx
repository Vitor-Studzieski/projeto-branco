"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { bootstrapFirstManager } from "../../services/api-client";
import { createClient } from "../../integrations/supabase/client";

export default function BootstrapPage() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [storeName, setStoreName] = useState("Loja 1");
  const [setupToken, setSetupToken] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setIsSubmitting(true);

    try {
      await bootstrapFirstManager({
        name: name.trim(),
        email: email.trim(),
        password,
        store_name: storeName.trim(),
        setup_token: setupToken,
      });

      const { error: signInError } = await createClient().auth.signInWithPassword({
        email: email.trim(),
        password,
      });
      if (signInError) throw signInError;

      router.replace("/");
      router.refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Não foi possível concluir a configuração.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="auth-shell">
      <section className="auth-card auth-card-wide" aria-labelledby="setup-title">
        <div className="auth-brand-mark">R</div>
        <p className="eyebrow">PRIMEIRA CONFIGURAÇÃO</p>
        <h1 id="setup-title">Criar gerente inicial</h1>
        <p className="auth-copy">O sistema criará o usuário no Supabase Auth e vinculará a primeira loja automaticamente.</p>

        <form className="auth-form" onSubmit={handleSubmit}>
          <label>Nome do gerente<input autoComplete="name" onChange={(event) => setName(event.target.value)} required value={name} /></label>
          <label>E-mail<input autoComplete="email" onChange={(event) => setEmail(event.target.value)} required type="email" value={email} /></label>
          <label>Senha inicial<input autoComplete="new-password" minLength={8} onChange={(event) => setPassword(event.target.value)} required type="password" value={password} /></label>
          <label>Nome da loja<input onChange={(event) => setStoreName(event.target.value)} required value={storeName} /></label>
          <label>Token de configuração inicial<input autoComplete="off" onChange={(event) => setSetupToken(event.target.value)} required type="password" value={setupToken} /></label>
          {error ? <p className="auth-error" role="alert">{error}</p> : null}
          <button className="primary-button auth-submit" disabled={isSubmitting} type="submit">
            {isSubmitting ? "Configurando..." : "Criar e entrar"}
          </button>
        </form>

        <p className="auth-footnote">Use esta tela uma única vez. Depois, novos usuários serão criados pelo painel do gerente.</p>
        <p className="auth-footnote"><Link className="auth-link" href="/login">Voltar para o login</Link></p>
      </section>
    </main>
  );
}
