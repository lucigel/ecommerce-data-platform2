export function Footer() {
  return (
    <footer className="border-t border-slate-200 bg-white">
      <div className="mx-auto max-w-7xl px-4 py-8 text-sm text-slate-500">
        <div className="flex flex-col items-center justify-between gap-2 sm:flex-row">
          <p className="font-semibold text-slate-700">
            Shop<span className="text-brand-600">Hub</span>
          </p>
          <p>Demo store for the E-Commerce Data Engineering Platform.</p>
          <p>© {new Date().getFullYear()}</p>
        </div>
      </div>
    </footer>
  );
}
