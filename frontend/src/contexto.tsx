import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { api, token } from "./api";
import type { Catalogo, Papel, Usuario } from "./tipos";

interface Contexto {
  usuario: Usuario | null;
  carregando: boolean;
  catalogo: Catalogo | null;
  entrar: (email: string, senha: string) => Promise<void>;
  cadastrar: (nome: string, email: string, senha: string) => Promise<void>;
  sair: () => void;
  tem: (papel: Papel) => boolean;
}

const Ctx = createContext<Contexto | null>(null);

export function ProvedorApp({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<Usuario | null>(null);
  const [carregando, setCarregando] = useState(!!token.ler());
  const [catalogo, setCatalogo] = useState<Catalogo | null>(null);

  useEffect(() => {
    api.catalogo().then(setCatalogo).catch(() => setCatalogo(null));
    if (!token.ler()) return;
    api
      .eu()
      .then(setUsuario)
      .catch(() => token.apagar())
      .finally(() => setCarregando(false));
  }, []);

  const entrar = useCallback(async (email: string, senha: string) => {
    const r = await api.entrar(email, senha);
    token.salvar(r.token);
    setUsuario(r.usuario);
  }, []);

  const cadastrar = useCallback(async (nome: string, email: string, senha: string) => {
    const r = await api.cadastrar(nome, email, senha);
    token.salvar(r.token);
    setUsuario(r.usuario);
  }, []);

  const sair = useCallback(() => {
    token.apagar();
    setUsuario(null);
  }, []);

  const tem = useCallback((papel: Papel) => !!usuario?.papeis.includes(papel), [usuario]);

  return (
    <Ctx.Provider value={{ usuario, carregando, catalogo, entrar, cadastrar, sair, tem }}>{children}</Ctx.Provider>
  );
}

export function useApp(): Contexto {
  const c = useContext(Ctx);
  if (!c) throw new Error("useApp fora do ProvedorApp");
  return c;
}
