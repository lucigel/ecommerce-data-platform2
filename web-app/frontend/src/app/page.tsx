"use client";

import { useQuery } from "@tanstack/react-query";
import { ArrowRight, ShieldCheck, Sparkles, Truck } from "lucide-react";
import Link from "next/link";
import { useEffect } from "react";

import { ProductCard, ProductGridSkeleton } from "@/components/product/product-card";
import { Recommendations } from "@/components/product/recommendations";
import { api } from "@/lib/api";
import { productVisual } from "@/lib/product-image";
import { trackEvent } from "@/lib/session";

export default function HomePage() {
  useEffect(() => {
    trackEvent("page_view", { page: "/" });
  }, []);

  const { data: categories } = useQuery({
    queryKey: ["categories"],
    queryFn: api.listCategories,
  });

  const { data: featured, isLoading } = useQuery({
    queryKey: ["products", "featured"],
    queryFn: () => api.listProducts({ page_size: 8, sort_by: "created_at", sort_order: "desc" }),
  });

  const { data: premium } = useQuery({
    queryKey: ["products", "premium"],
    queryFn: () => api.listProducts({ page_size: 4, sort_by: "price", sort_order: "desc" }),
  });

  const topCategories = (categories ?? []).filter((c) => c.parent_id === null).slice(0, 6);

  return (
    <div className="space-y-14">
      {/* Hero */}
      <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-brand-600 via-brand-700 to-indigo-900 px-8 py-16 text-white sm:px-12">
        <div className="absolute -right-16 -top-16 h-72 w-72 rounded-full bg-white/10 blur-2xl" />
        <div className="absolute -bottom-24 -left-10 h-72 w-72 rounded-full bg-indigo-400/20 blur-3xl" />
        <div className="relative max-w-xl">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-3 py-1 text-xs font-medium backdrop-blur">
            <Sparkles className="h-3.5 w-3.5" /> Fresh arrivals every week
          </span>
          <h1 className="mt-4 text-4xl font-bold leading-tight sm:text-5xl">
            Everything you need, delivered fast.
          </h1>
          <p className="mt-4 max-w-md text-lg text-brand-100">
            Electronics, fashion, home goods and more — curated in one modern store.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link
              href="/products"
              className="inline-flex items-center gap-2 rounded-xl bg-white px-6 py-3 font-semibold text-brand-700 shadow-lg transition hover:bg-brand-50"
            >
              Shop all products <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              href="/products?sort=price:asc"
              className="inline-flex items-center gap-2 rounded-xl border border-white/30 px-6 py-3 font-semibold text-white transition hover:bg-white/10"
            >
              Best deals
            </Link>
          </div>
        </div>
      </section>

      {/* Trust badges */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        {[
          { icon: Truck, title: "Free shipping", desc: "On every order, no minimum" },
          { icon: ShieldCheck, title: "Secure checkout", desc: "Your data stays protected" },
          { icon: Sparkles, title: "AI recommendations", desc: "Picks tailored to you" },
        ].map((f) => (
          <div
            key={f.title}
            className="flex items-center gap-4 rounded-2xl border border-slate-200 bg-white p-5"
          >
            <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
              <f.icon className="h-5 w-5" />
            </span>
            <div>
              <p className="font-semibold text-slate-800">{f.title}</p>
              <p className="text-sm text-slate-500">{f.desc}</p>
            </div>
          </div>
        ))}
      </section>

      {/* Categories */}
      {topCategories.length > 0 && (
        <section>
          <h2 className="mb-5 text-2xl font-bold text-slate-900">Shop by category</h2>
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
            {topCategories.map((c) => {
              const v = productVisual({ name: c.name, category: { id: c.id, name: c.name, slug: c.slug, parent_id: null } });
              return (
                <Link
                  key={c.id}
                  href={`/products?category_id=${c.id}`}
                  className={`group relative flex h-28 flex-col justify-end overflow-hidden rounded-2xl bg-gradient-to-br ${v.gradient} p-4 text-white shadow-sm transition hover:shadow-lg`}
                >
                  <span className="absolute right-2 top-2 text-3xl opacity-40 transition group-hover:scale-110">
                    {v.emoji}
                  </span>
                  <span className="relative text-sm font-semibold drop-shadow">{c.name}</span>
                </Link>
              );
            })}
          </div>
        </section>
      )}

      {/* Personalized recommendations (signed-in users only) */}
      <Recommendations />

      {/* New arrivals */}
      <section>
        <div className="mb-5 flex items-end justify-between">
          <div>
            <h2 className="text-2xl font-bold text-slate-900">New arrivals</h2>
            <p className="text-sm text-slate-500">Fresh in the store</p>
          </div>
          <Link href="/products" className="text-sm font-medium text-brand-600 hover:underline">
            View all →
          </Link>
        </div>
        {isLoading ? (
          <ProductGridSkeleton />
        ) : (
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
            {featured?.data.map((p) => (
              <ProductCard key={p.id} product={p} />
            ))}
          </div>
        )}
      </section>

      {/* Premium picks */}
      {premium && premium.data.length > 0 && (
        <section>
          <div className="mb-5 flex items-end justify-between">
            <div>
              <h2 className="text-2xl font-bold text-slate-900">Premium picks</h2>
              <p className="text-sm text-slate-500">Top-tier products worth the splurge</p>
            </div>
            <Link
              href="/products?sort=price:desc"
              className="text-sm font-medium text-brand-600 hover:underline"
            >
              View all →
            </Link>
          </div>
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
            {premium.data.map((p) => (
              <ProductCard key={p.id} product={p} />
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
