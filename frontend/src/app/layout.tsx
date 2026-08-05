import type { Metadata } from "next";
import "../styles/globals.css";

export const metadata: Metadata = {
  title: "Controle de Embalagens · Rotisseria",
  description: "Controle de estoque e solicitações de embalagens da Loja 1.",
  icons: { icon: "/favicon.svg", shortcut: "/favicon.svg" },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="pt-BR"><body>{children}</body></html>;
}
