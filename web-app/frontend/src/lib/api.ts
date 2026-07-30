import axios, { AxiosError } from "axios";

import { getToken } from "./auth-token";
import type {
  Cart,
  Category,
  Order,
  Paginated,
  PaymentMethod,
  Product,
  Recommendation,
  Review,
  User,
} from "./types";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

// Same-origin base — Next.js rewrites proxy /api/* to the backend (see next.config.mjs).
export const http = axios.create({ baseURL: "/api" });

http.interceptors.request.use((config) => {
  const token = getToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  config.headers["X-Request-ID"] = crypto.randomUUID();
  return config;
});

http.interceptors.response.use(
  (res) => res,
  (error: AxiosError<{ message?: string; detail?: string }>) => {
    const status = error.response?.status ?? 0;
    const body = error.response?.data;
    const message =
      body?.message ||
      body?.detail ||
      error.message ||
      "Something went wrong. Please try again.";
    return Promise.reject(new ApiError(message, status));
  },
);

// ---- Params ----
export interface ProductListParams {
  page?: number;
  page_size?: number;
  category_id?: string;
  min_price?: number;
  max_price?: number;
  search?: string;
  sort_by?: "price" | "name" | "created_at";
  sort_order?: "asc" | "desc";
}

// ---- Auth ----
export const api = {
  register: (data: { email: string; password: string; name: string; phone?: string }) =>
    http.post<User>("/auth/register", data).then((r) => r.data),

  login: (data: { email: string; password: string }) =>
    http
      .post<{ access_token: string; token_type: string }>("/auth/login", data)
      .then((r) => r.data),

  me: () => http.get<User>("/users/me").then((r) => r.data),

  updateProfile: (data: Partial<Pick<User, "name" | "phone" | "address">>) =>
    http.put<User>("/users/me", data).then((r) => r.data),

  // ---- Products ----
  listProducts: (params: ProductListParams = {}) =>
    http.get<Paginated<Product>>("/products", { params }).then((r) => r.data),

  searchProducts: (q: string) =>
    http
      .get<{ data: Product[]; query: string; results_count: number; search_type: string }>(
        "/products/search",
        { params: { q } },
      )
      .then((r) => r.data),

  getProduct: (id: string) => http.get<Product>(`/products/${id}`).then((r) => r.data),

  listCategories: () => http.get<Category[]>("/products/categories").then((r) => r.data),

  listReviews: (productId: string) =>
    http.get<Review[]>(`/products/${productId}/reviews`).then((r) => r.data),

  createReview: (productId: string, data: { rating: number; comment?: string }) =>
    http.post<Review>(`/products/${productId}/reviews`, data).then((r) => r.data),

  // ---- Cart ----
  getCart: () => http.get<Cart>("/cart").then((r) => r.data),

  addToCart: (product_id: string, quantity: number) =>
    http.post("/cart/items", { product_id, quantity }).then((r) => r.data),

  updateCartItem: (product_id: string, quantity: number) =>
    http.put(`/cart/items/${product_id}`, { product_id, quantity }).then((r) => r.data),

  removeFromCart: (product_id: string) =>
    http.delete(`/cart/items/${product_id}`).then((r) => r.data),

  // ---- Orders ----
  createOrder: (data: {
    shipping_address: Record<string, string>;
    payment_method: PaymentMethod;
    notes?: string;
  }) => http.post<Order>("/orders", data).then((r) => r.data),

  listOrders: (params: { page?: number; page_size?: number } = {}) =>
    http.get<Paginated<Order>>("/orders", { params }).then((r) => r.data),

  getOrder: (id: string) => http.get<Order>(`/orders/${id}`).then((r) => r.data),

  // ---- AI ----
  getRecommendations: () =>
    http.post<Recommendation>("/ai/recommendations").then((r) => r.data),

  getRelatedProducts: (productId: string) =>
    http.get<Product[]>(`/ai/recommendations/related/${productId}`).then((r) => r.data),

  clickRecommendation: (recommendationId: string, product_id: string) =>
    http.post(`/ai/recommendations/${recommendationId}/click`, { product_id }).then((r) => r.data),

  chat: (session_id: string, message: string) =>
    http
      .post<{ message_id: string; reply: string; source: string }>("/ai/chat", {
        session_id,
        message,
      })
      .then((r) => r.data),
};
