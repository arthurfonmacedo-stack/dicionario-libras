import { useEffect, useId, useRef, useState, type ReactNode } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { useApp } from "./contexto";
import { ROTULO_STATUS, type Papel, type Sinal, type StatusProposta } from "./tipos";

/** Define o título da aba (WCAG 2.4.2) e move o foco para o h1 ao trocar de página. */
export function usePagina(titulo: string) {
  useEffect(() => {
    document.title = `${titulo} · Dicionário de Libras`;
  }, [titulo]);
}

export function Titulo({ children }: { children: ReactNode }) {
  const ref = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    ref.current?.focus({ preventScroll: true });
  }, []);
  return (
    <h1 ref={ref} tabIndex={-1}>
      {children}
    </h1>
  );
}

export function Exige({ papel, children }: { papel?: Papel; children: ReactNode }) {
  const { usuario, carregando, tem } = useApp();
  const local = useLocation();
  if (carregando) return <Carregando />;
  if (!usuario) return <Navigate to="/entrar" replace state={{ voltar: local.pathname }} />;
  if (papel && !tem(papel)) return <Aviso tipo="erro">Você não tem permissão para acessar esta página.</Aviso>;
  return <>{children}</>;
}

export function Carregando({ texto = "Carregando…" }: { texto?: string }) {
  return (
    <p className="carregando" role="status">
      <span className="spinner" aria-hidden="true" /> {texto}
    </p>
  );
}

export function Aviso({ tipo = "info", children }: { tipo?: "info" | "erro" | "sucesso" | "alerta"; children: ReactNode }) {
  return (
    <div className={`aviso aviso-${tipo}`} role={tipo === "erro" ? "alert" : "status"}>
      {children}
    </div>
  );
}

export function SeloStatus({ status }: { status: StatusProposta }) {
  return <span className={`selo selo-${status.toLowerCase()}`}>{ROTULO_STATUS[status]}</span>;
}

export function Campo({
  rotulo,
  dica,
  erro,
  obrigatorio,
  children,
}: {
  rotulo: string;
  dica?: string;
  erro?: string;
  obrigatorio?: boolean;
  children: (props: { id: string; "aria-describedby"?: string; "aria-invalid"?: boolean; required?: boolean }) => ReactNode;
}) {
  const id = useId();
  const descricoes = [dica && `${id}-dica`, erro && `${id}-erro`].filter(Boolean).join(" ") || undefined;
  return (
    <div className="campo">
      <label htmlFor={id}>
        {rotulo}
        {obrigatorio ? <span className="obrigatorio"> (obrigatório)</span> : <span className="opcional"> (opcional)</span>}
      </label>
      {dica && (
        <p className="dica" id={`${id}-dica`}>
          {dica}
        </p>
      )}
      {children({ id, "aria-describedby": descricoes, "aria-invalid": erro ? true : undefined, required: obrigatorio })}
      {erro && (
        <p className="erro-campo" id={`${id}-erro`}>
          {erro}
        </p>
      )}
    </div>
  );
}

export function formatarData(iso: string): string {
  return new Date(iso).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });
}

const VELOCIDADES = [0.5, 0.75, 1];

/** Player do sinal (RF14): pausa, repetição e velocidade reduzida, operável por teclado. */
export function PlayerSinal({ url, rotulo }: { url: string; rotulo: string }) {
  const ref = useRef<HTMLVideoElement>(null);
  const [tocando, setTocando] = useState(false);
  const [repetir, setRepetir] = useState(true);
  const [velocidade, setVelocidade] = useState(1);

  useEffect(() => {
    if (ref.current) ref.current.playbackRate = velocidade;
  }, [velocidade, url]);

  const alternar = () => {
    const v = ref.current;
    if (!v) return;
    if (v.paused) void v.play();
    else v.pause();
  };

  return (
    <figure className="player">
      <video
        ref={ref}
        src={url}
        loop={repetir}
        muted
        playsInline
        preload="metadata"
        onPlay={() => setTocando(true)}
        onPause={() => setTocando(false)}
        onClick={alternar}
        aria-label={rotulo}
      />
      <div className="player-controles" role="group" aria-label="Controles do vídeo">
        <button type="button" className="botao botao-primario" onClick={alternar}>
          {tocando ? "❚❚ Pausar" : "▶ Reproduzir"}
        </button>
        <button
          type="button"
          className="botao"
          onClick={() => {
            const v = ref.current;
            if (v) {
              v.currentTime = 0;
              void v.play();
            }
          }}
        >
          ↺ Do início
        </button>
        <label className="alternador">
          <input type="checkbox" checked={repetir} onChange={(e) => setRepetir(e.target.checked)} /> Repetir
        </label>
        <div className="velocidades" role="radiogroup" aria-label="Velocidade">
          {VELOCIDADES.map((v) => (
            <label key={v} className={velocidade === v ? "ativa" : ""}>
              <input type="radio" name={`vel-${url}`} checked={velocidade === v} onChange={() => setVelocidade(v)} />
              {v === 1 ? "Normal" : `${v}×`}
            </label>
          ))}
        </div>
      </div>
    </figure>
  );
}

export function SemVideo({ texto = "Este sinal ainda não tem vídeo." }: { texto?: string }) {
  return (
    <div className="sem-video" role="img" aria-label={texto}>
      <span aria-hidden="true">🎬</span>
      <p>{texto}</p>
    </div>
  );
}

export function rotuloRegiao(s: Pick<Sinal, "regiao">): string {
  return s.regiao.sigla === "NAC" ? "Nacional" : s.regiao.sigla;
}
