"use client";

import { useQuery } from "@tanstack/react-query";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect } from "react";

import { ProductCard, ProductGridSkeleton } from "@/components/product/product-card";
import { EmptyState } from "@/components/ui/misc";
import { api } from "@/lib/api";
import { trackEvent } from "@/lib/session";

function SearchContent() {
  const sp = useSearchParams();
  const q = sp.get("q") ?? "";

  const { data, isLoading } = useQuery({
    queryKey: ["search", q],
    queryFn: () => api.searchProducts(q),
    enabled: q.length > 0,
  });

  useEffect(() => {
    if (q && data) {
      trackEvent("search", {
        query: q,
        results_count: data.results_count,
        search_type: data.search_type,
      });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [q, data?.results_count]);

  return (
    <div>
      <h1 className="mb-1 text-xl font-bold text-slate-900">Search results</h1>
      <p className="mb-6 text-sm text-slate-500">
        {q ? (
          <>
            for <span className="font-medium text-slate-700">“{q}”</span>
            {data && ` — ${data.results_count} found`}
            {data?.search_type === "semantic" && (
              <span className="ml-2 rounded-full bg-brand-50 px-2 py-0.5 text-xs font-medium text-brand-700">
                semantic
              </span>
            )}
          </>
        ) : (
          "Type a query in the search bar above."
        )}
      </p>

      {isLoading ? (
        <ProductGridSkeleton />
      ) : !data || data.data.length === 0 ? (
        <EmptyState
          title="No products found"
          description={q ? `Nothing matched “${q}”.` : "Enter a search term to begin."}
          action={{ label: "Browse all products", href: "/products" }}
        />
      ) : (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
          {data.data.map((p) => (
            <ProductCard key={p.id} product={p} />
          ))}
        </div>
      )}
    </div>
  );
}

export default function SearchPage() {
  return (
    <Suspense fallback={<ProductGridSkeleton />}>
      <SearchContent />
    </Suspense>
  );
}
