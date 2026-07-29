"use client";

import { useQuery } from "@tanstack/react-query";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect } from "react";

import { ProductCard, ProductGridSkeleton } from "@/components/product/product-card";
import { Select } from "@/components/ui/input";
import { EmptyState } from "@/components/ui/misc";
import { api, type ProductListParams } from "@/lib/api";
import { trackEvent } from "@/lib/session";

const PAGE_SIZE = 12;

function ProductsContent() {
  const router = useRouter();
  const sp = useSearchParams();

  const page = Number(sp.get("page") ?? "1");
  const categoryId = sp.get("category_id") ?? "";
  const sort = sp.get("sort") ?? "created_at:desc";
  const minPrice = sp.get("min_price") ?? "";
  const maxPrice = sp.get("max_price") ?? "";

  useEffect(() => {
    trackEvent("page_view", { page: "/products" });
  }, []);

  const setParam = (key: string, value: string) => {
    const next = new URLSearchParams(sp.toString());
    if (value) next.set(key, value);
    else next.delete(key);
    if (key !== "page") next.delete("page"); // reset pagination on filter change
    router.push(`/products?${next.toString()}`);
  };

  const [sort_by, sort_order] = sort.split(":") as [
    ProductListParams["sort_by"],
    ProductListParams["sort_order"],
  ];

  const { data: categories } = useQuery({
    queryKey: ["categories"],
    queryFn: api.listCategories,
  });

  const { data, isLoading } = useQuery({
    queryKey: ["products", { page, categoryId, sort, minPrice, maxPrice }],
    queryFn: () =>
      api.listProducts({
        page,
        page_size: PAGE_SIZE,
        category_id: categoryId || undefined,
        min_price: minPrice ? Number(minPrice) : undefined,
        max_price: maxPrice ? Number(maxPrice) : undefined,
        sort_by,
        sort_order,
      }),
  });

  const totalPages = data ? Math.ceil(data.total / PAGE_SIZE) : 1;

  return (
    <div className="grid gap-6 lg:grid-cols-[220px_1fr]">
      {/* Filters sidebar */}
      <aside className="space-y-5">
        <div>
          <label className="mb-1.5 block text-sm font-semibold text-slate-700">Category</label>
          <Select value={categoryId} onChange={(e) => setParam("category_id", e.target.value)}>
            <option value="">All categories</option>
            {categories?.map((c) => (
              <option key={c.id} value={c.id}>
                {c.parent_id ? `— ${c.name}` : c.name}
              </option>
            ))}
          </Select>
        </div>

        <div>
          <label className="mb-1.5 block text-sm font-semibold text-slate-700">Price range</label>
          <div className="flex items-center gap-2">
            <input
              type="number"
              placeholder="Min"
              defaultValue={minPrice}
              onBlur={(e) => setParam("min_price", e.target.value)}
              className="h-9 w-full rounded-lg border border-slate-300 px-2 text-sm"
            />
            <span className="text-slate-400">–</span>
            <input
              type="number"
              placeholder="Max"
              defaultValue={maxPrice}
              onBlur={(e) => setParam("max_price", e.target.value)}
              className="h-9 w-full rounded-lg border border-slate-300 px-2 text-sm"
            />
          </div>
        </div>

        <div>
          <label className="mb-1.5 block text-sm font-semibold text-slate-700">Sort by</label>
          <Select value={sort} onChange={(e) => setParam("sort", e.target.value)}>
            <option value="created_at:desc">Newest</option>
            <option value="price:asc">Price: Low to High</option>
            <option value="price:desc">Price: High to Low</option>
            <option value="name:asc">Name: A–Z</option>
          </Select>
        </div>
      </aside>

      {/* Grid */}
      <div>
        <div className="mb-4 flex items-center justify-between">
          <h1 className="text-xl font-bold text-slate-900">Products</h1>
          {data && <span className="text-sm text-slate-500">{data.total} items</span>}
        </div>

        {isLoading ? (
          <ProductGridSkeleton count={PAGE_SIZE} />
        ) : !data || data.data.length === 0 ? (
          <EmptyState title="No products found" description="Try adjusting your filters." />
        ) : (
          <>
            <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
              {data.data.map((p) => (
                <ProductCard key={p.id} product={p} />
              ))}
            </div>

            {totalPages > 1 && (
              <div className="mt-8 flex items-center justify-center gap-2">
                <button
                  disabled={page <= 1}
                  onClick={() => setParam("page", String(page - 1))}
                  className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm disabled:opacity-40"
                >
                  Previous
                </button>
                <span className="text-sm text-slate-600">
                  Page {page} of {totalPages}
                </span>
                <button
                  disabled={page >= totalPages}
                  onClick={() => setParam("page", String(page + 1))}
                  className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm disabled:opacity-40"
                >
                  Next
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}

export default function ProductsPage() {
  return (
    <Suspense fallback={<ProductGridSkeleton count={PAGE_SIZE} />}>
      <ProductsContent />
    </Suspense>
  );
}
