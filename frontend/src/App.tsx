import { useEffect, useState } from "react";
import { Link, NavLink, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import { api } from "./api";
import { Exige } from "./componentes";
import { useApp } from "./contexto";
import Avaliar from "./paginas/Avaliar";
import Busca from "./paginas/Busca";
import Curadoria from "./paginas/Curadoria";
import EditarVerbete from "./paginas/EditarVerbete";
import { Cadastro, Entrar } from "./paginas/Conta";
import MinhasPropostas from "./paginas/MinhasPropostas";
import NaoEncontrada from "./paginas/NaoEncontrada";
import Notificacoes from "./paginas/Notificacoes";
import Propor from "./paginas/Propor";
import PropostaDetalhe from "./paginas/PropostaDetalhe";
import VerbetePagina from "./paginas/Verbete";

function useNaoLidas(): number {
  const { usuario } = useApp();
  const local = useLocation();
  const [total, setTotal] = useState(0);
  useEffect(() => {
    if (!usuario) {
      setTotal(0);
      return;
    }
    let ativo = true;
    const carregar = () =>
      api
        .notificacoes()
        .then((n) => ativo && setTotal(n.filter((x) => !x.lida).length))
        .catch(() => undefined);
    carregar();
    const t = window.setInterval(carregar, 30000);
    return () => {
      ativo = false;
      window.clearInterval(t);
    };
  }, [usuario, local.pathname]);
  return total;
}

function Cabecalho() {
  const { usuario, tem, sair } = useApp();
  const naoLidas = useNaoLidas();
  const navegar = useNavigate();
  return (
    <header className="cabecalho">
      <div className="cabecalho-interno">
        <Link to="/" className="marca">
          <span className="marca-icone" aria-hidden="true">
            🤟
          </span>
          <span>
            Dicionário <strong>de Libras</strong>
          </span>
        </Link>
        <nav aria-label="Principal">
          <ul className="menu">
            <li>
              <NavLink to="/" end>
                Buscar
              </NavLink>
            </li>
            {usuario && tem("COLABORADOR") && (
              <>
                <li>
                  <NavLink to="/propor">Propor sinal</NavLink>
                </li>
                <li>
                  <NavLink to="/minhas-propostas">Minhas propostas</NavLink>
                </li>
              </>
            )}
            {usuario && tem("CURADOR") && (
              <li>
                <NavLink to="/curadoria">Curadoria</NavLink>
              </li>
            )}
            {usuario && (
              <li>
                <NavLink to="/notificacoes" className="link-notificacoes">
                  Notificações
                  {naoLidas > 0 && (
                    <span className="contador">
                      {naoLidas}
                      <span className="visualmente-oculto"> não lidas</span>
                    </span>
                  )}
                </NavLink>
              </li>
            )}
          </ul>
        </nav>
        <div className="conta">
          {usuario ? (
            <>
              <span className="conta-nome">{usuario.nome}</span>
              <button
                type="button"
                className="botao botao-fantasma"
                onClick={() => {
                  sair();
                  navegar("/");
                }}
              >
                Sair
              </button>
            </>
          ) : (
            <>
              <Link to="/entrar" className="botao botao-fantasma">
                Entrar
              </Link>
              <Link to="/cadastro" className="botao botao-primario">
                Quero colaborar
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}

export default function App() {
  return (
    <>
      <a href="#conteudo" className="pular">
        Pular para o conteúdo
      </a>
      <Cabecalho />
      <main id="conteudo" className="conteudo">
        <Routes>
          <Route path="/" element={<Busca />} />
          <Route path="/verbetes/:id" element={<VerbetePagina />} />
          <Route path="/entrar" element={<Entrar />} />
          <Route path="/cadastro" element={<Cadastro />} />
          <Route path="/propor" element={<Exige papel="COLABORADOR"><Propor /></Exige>} />
          <Route path="/propostas/:id/editar" element={<Exige><Propor /></Exige>} />
          <Route path="/minhas-propostas" element={<Exige><MinhasPropostas /></Exige>} />
          <Route path="/minhas-propostas/:id" element={<Exige><PropostaDetalhe /></Exige>} />
          <Route path="/curadoria" element={<Exige papel="CURADOR"><Curadoria /></Exige>} />
          <Route path="/curadoria/:id" element={<Exige papel="CURADOR"><Avaliar /></Exige>} />
          <Route path="/verbetes/:id/editar" element={<Exige papel="CURADOR"><EditarVerbete /></Exige>} />
          <Route path="/notificacoes" element={<Exige><Notificacoes /></Exige>} />
          <Route path="*" element={<NaoEncontrada />} />
        </Routes>
      </main>
      <footer className="rodape">
        <p>
          Protótipo acadêmico — Análise e Modelagem de Sistemas, UDESC 2026. Inspirado no Dicionário de Libras do
          INES. Os sinais de exemplo são ilustrativos.
        </p>
      </footer>
    </>
  );
}
