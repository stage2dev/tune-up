/** Pilula com o numero de avisos; some quando nao ha nenhum. */
export function SeloAlertas({ total, um = 'alerta', varios = 'alertas' }: { total?: number; um?: string; varios?: string }) {
  if (!total || total <= 0) return null;
  return (
    <span
      role="img"
      className="shrink-0 min-w-5 h-5 px-1.5 grid place-items-center rounded-full text-xs font-medium bg-[var(--color-attention-text)] text-[var(--color-on-accent)]"
      aria-label={`${total} ${total === 1 ? um : varios}`}
    >
      {total}
    </span>
  );
}
