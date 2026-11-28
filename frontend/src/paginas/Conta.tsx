import { useState, type FormEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Aviso, Campo, Titulo, usePagina } from "../componentes";
import { useApp } from "../contexto";

function useVoltar() {
  const local = useLocation();
  const navegar = useNavigate();
  const destino = (local.state as { voltar?: string } | null)?.voltar ?? "/";
  return () => navegar(destino, { replace: true });
}

export function Entrar() {
  usePagina("Entrar");
  const { entrar } = useApp();
  const voltar = useVoltar();
  const [email, setEmail] = useState("");
  const [senha, setSenha] = useState("");
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);

  const enviar = async (e: FormEvent) => {
    e.preventDefault();
    setErro("");
    setEnviando(true);
    try {
      await entrar(email, senha);
      voltar();
    } catch (err) {
      setErro((err as Error).message);
    } finally {
      setEnviando(false);
    }
  };

  return (
    <div className="cartao cartao-estreito">
      <Titulo>Entrar</Titulo>
      {erro && <Aviso tipo="erro">{erro}</Aviso>}
      <form onSubmit={enviar}>
        <Campo rotulo="E-mail" obrigatorio>
          {(p) => <input {...p} type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} />}
        </Campo>
        <Campo rotulo="Senha" obrigatorio>
          {(p) => <input {...p} type="password" autoComplete="current-password" value={senha} onChange={(e) => setSenha(e.target.value)} />}
        </Campo>
        <button className="botao botao-primario botao-bloco" disabled={enviando}>
          {enviando ? "Entrando…" : "Entrar"}
        </button>
      </form>
      <p className="rodape-cartao">
        Ainda não tem conta? <Link to="/cadastro">Cadastre-se para colaborar</Link>.
      </p>
    </div>
  );
}

export function Cadastro() {
  usePagina("Cadastro");
  const { cadastrar } = useApp();
  const voltar = useVoltar();
  const [nome, setNome] = useState("");
  const [email, setEmail] = useState("");
  const [senha, setSenha] = useState("");
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);

  const enviar = async (e: FormEvent) => {
    e.preventDefault();
    setErro("");
    if (senha.length < 8) {
      setErro("A senha precisa ter pelo menos 8 caracteres.");
      return;
    }
    setEnviando(true);
    try {
      await cadastrar(nome, email, senha);
      voltar();
    } catch (err) {
      setErro((err as Error).message);
    } finally {
      setEnviando(false);
    }
  };

  return (
    <div className="cartao cartao-estreito">
      <Titulo>Quero colaborar</Titulo>
      <p>
        Com uma conta você pode propor sinais novos e variações regionais. Cada proposta é revisada por um curador
        especialista em Libras antes de ser publicada.
      </p>
      {erro && <Aviso tipo="erro">{erro}</Aviso>}
      <form onSubmit={enviar}>
        <Campo rotulo="Nome" obrigatorio>
          {(p) => <input {...p} autoComplete="name" value={nome} onChange={(e) => setNome(e.target.value)} />}
        </Campo>
        <Campo rotulo="E-mail" dica="Usado só para avisar sobre as suas propostas." obrigatorio>
          {(p) => <input {...p} type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} />}
        </Campo>
        <Campo rotulo="Senha" dica="Pelo menos 8 caracteres." obrigatorio>
          {(p) => <input {...p} type="password" autoComplete="new-password" minLength={8} value={senha} onChange={(e) => setSenha(e.target.value)} />}
        </Campo>
        <button className="botao botao-primario botao-bloco" disabled={enviando}>
          {enviando ? "Criando conta…" : "Criar conta"}
        </button>
      </form>
      <p className="rodape-cartao">
        Já tem conta? <Link to="/entrar">Entrar</Link>.
      </p>
    </div>
  );
}
