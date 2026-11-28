import { Link } from "react-router-dom";
import { Titulo, usePagina } from "../componentes";

export default function NaoEncontrada() {
  usePagina("Página não encontrada");
  return (
    <div className="cartao cartao-estreito">
      <Titulo>Página não encontrada</Titulo>
      <p>
        O endereço não existe ou foi removido. <Link to="/">Voltar para a busca</Link>.
      </p>
    </div>
  );
}
