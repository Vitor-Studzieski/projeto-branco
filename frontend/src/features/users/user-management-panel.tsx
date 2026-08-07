"use client";

import { FormEvent, useEffect, useState } from "react";

import { createUser, listUsers, updateUser } from "../../services/api-client";
import type { UserRead, UserRole } from "../../types/users";

const roleLabels: Record<UserRole, string> = {
  kitchen: "Cozinha",
  manager: "Gestor",
  receiving: "Recebimento",
};

export default function UserManagementPanel({ storeId }: { storeId: string }) {
  const [users, setUsers] = useState<UserRead[]>([]);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<UserRole>("kitchen");
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);

  useEffect(() => {
    let mounted = true;
    void listUsers(storeId)
      .then((result) => {
        if (mounted) setUsers(result);
      })
      .catch((cause) => {
        if (mounted) setError(cause instanceof Error ? cause.message : "Não foi possível carregar a equipe.");
      })
      .finally(() => {
        if (mounted) setIsLoading(false);
      });
    return () => {
      mounted = false;
    };
  }, [storeId]);

  async function handleCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setIsSaving(true);
    try {
      const created = await createUser({
        store_id: storeId,
        name,
        email,
        password,
        role,
      });
      setUsers((current) => [...current, created].sort((a, b) => a.name.localeCompare(b.name)));
      setName("");
      setEmail("");
      setPassword("");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Não foi possível criar o usuário.");
    } finally {
      setIsSaving(false);
    }
  }

  async function toggleUser(user: UserRead) {
    setError(null);
    try {
      const updated = await updateUser(user.id, storeId, { active: !user.active });
      setUsers((current) => current.map((item) => (item.id === updated.id ? updated : item)));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Não foi possível atualizar o usuário.");
    }
  }

  return (
    <section className="module-panel" aria-labelledby="users-title">
      <div className="section-heading">
        <div>
          <p className="eyebrow">EQUIPE DA LOJA</p>
          <h2 id="users-title">Usuários e permissões</h2>
          <p>Crie acessos para cozinha, recebimento e gestão pelo Supabase Auth.</p>
        </div>
      </div>

      <div className="module-columns">
        <form className="simple-card module-form" onSubmit={handleCreate}>
          <h3>Novo usuário</h3>
          <label>Nome<input required value={name} onChange={(event) => setName(event.target.value)} /></label>
          <label>E-mail<input required type="email" value={email} onChange={(event) => setEmail(event.target.value)} /></label>
          <label>Senha inicial<input required minLength={8} type="password" value={password} onChange={(event) => setPassword(event.target.value)} /></label>
          <label>Perfil<select value={role} onChange={(event) => setRole(event.target.value as UserRole)}><option value="kitchen">Cozinha</option><option value="receiving">Recebimento</option><option value="manager">Gestor</option></select></label>
          {error ? <p className="auth-error" role="alert">{error}</p> : null}
          <button className="primary-button" disabled={isSaving} type="submit">{isSaving ? "Criando..." : "Criar acesso"} <span>→</span></button>
        </form>

        <div className="simple-card module-list">
          <h3>Acessos cadastrados</h3>
          {isLoading ? <p className="empty-state">Carregando equipe...</p> : null}
          {!isLoading && !users.length ? <p className="empty-state">Nenhum usuário vinculado a esta loja.</p> : null}
          {users.map((user) => (
            <div className="user-row" key={user.id}>
              <div className="avatar small-avatar">{user.name.slice(0, 2).toUpperCase()}</div>
              <div><strong>{user.name}</strong><span>{user.email}</span></div>
              <span className="role-badge">{roleLabels[user.role]}</span>
              <button className="text-button" onClick={() => void toggleUser(user)} type="button">{user.active ? "Desativar" : "Reativar"}</button>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
