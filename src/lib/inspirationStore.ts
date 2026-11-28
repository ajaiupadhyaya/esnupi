/**
 * Data layer for /inspiration — a public wall of pictures that only signed-in
 * editors can change. Schema, bucket and policies: `supabase/inspiration_wall.sql`.
 *
 * This page keeps its own Supabase client. The shared one in `supabaseClient.ts`
 * is deliberately session-less (the photobook and visitor log are anonymous);
 * signing in here needs a session that survives a reload, under its own
 * storage key so the two never collide.
 */
import { createClient, type Session } from "@supabase/supabase-js";

const url = import.meta.env.VITE_SUPABASE_URL ?? import.meta.env.NEXT_PUBLIC_SUPABASE_URL;
const anonKey =
  import.meta.env.VITE_SUPABASE_ANON_KEY ?? import.meta.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY;

export const hasInspirationBackend = Boolean(url && anonKey);

const client = hasInspirationBackend
  ? createClient(url!, anonKey!, {
      auth: {
        persistSession: true,
        autoRefreshToken: true,
        detectSessionInUrl: false,
        storageKey: "esnupi-inspiration-auth",
      },
    })
  : null;

const BUCKET = "inspiration";
const TABLE = "inspiration_items";
const COLUMNS = "id,storage_path,width,height,blurb,created_at";

export const MAX_BLURB_LENGTH = 2000;
/** Long edge after resizing. Plenty for a 5-column wall and a full-screen view. */
const MAX_EDGE = 2400;
/** Before compression. Phone photos are ~3–12 MB; this just refuses absurd files. */
const MAX_SOURCE_BYTES = 40 * 1024 * 1024;

export type InspirationItem = {
  id: string;
  storage_path: string;
  width: number | null;
  height: number | null;
  blurb: string;
  created_at: string;
};

function requireClient() {
  if (!client) throw new Error("Supabase isn't configured for this site.");
  return client;
}

export function publicUrl(storagePath: string): string {
  if (!client) return "";
  return client.storage.from(BUCKET).getPublicUrl(storagePath).data.publicUrl;
}

/* ------------------------------------------------------------------ read -- */

export async function loadItems(): Promise<InspirationItem[]> {
  if (!client) return [];
  const { data, error } = await client
    .from(TABLE)
    .select(COLUMNS)
    .order("created_at", { ascending: false })
    .limit(1000);
  if (error) throw error;
  return (data ?? []) as InspirationItem[];
}

/* ------------------------------------------------------------------ auth -- */

export async function getSession(): Promise<Session | null> {
  if (!client) return null;
  const { data } = await client.auth.getSession();
  return data.session;
}

export function onAuthChange(cb: (session: Session | null) => void): () => void {
  if (!client) return () => {};
  const { data } = client.auth.onAuthStateChange((_event, session) => cb(session));
  return () => data.subscription.unsubscribe();
}

export async function signIn(email: string, password: string): Promise<void> {
  const { error } = await requireClient().auth.signInWithPassword({ email, password });
  if (error) throw error;
}

export async function signOut(): Promise<void> {
  if (!client) return;
  await client.auth.signOut();
}

/** Signed in is not enough — the account also has to be on the editors list. */
export async function isEditor(): Promise<boolean> {
  if (!client) return false;
  const { data, error } = await client.rpc("is_inspiration_editor");
  if (error) return false;
  return data === true;
}

/* ----------------------------------------------------------------- write -- */

type Prepared = { blob: Blob; ext: string; width: number; height: number };

function canvasToBlob(canvas: HTMLCanvasElement, type: string, quality: number) {
  return new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, type, quality));
}

/**
 * Resize to MAX_EDGE and re-encode as WebP (JPEG where the browser can't
 * encode WebP — older Safari silently hands back a PNG instead). GIFs are
 * uploaded untouched so they keep moving. EXIF orientation is applied by
 * `createImageBitmap`, and re-encoding strips the rest of the metadata —
 * including GPS — which matters for photos straight off a phone.
 */
async function prepareImage(file: File): Promise<Prepared> {
  if (!file.type.startsWith("image/")) throw new Error(`${file.name} isn't an image.`);
  if (file.size > MAX_SOURCE_BYTES) throw new Error(`${file.name} is over 40 MB.`);

  let bitmap: ImageBitmap;
  try {
    bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
  } catch {
    throw new Error(`Couldn't read ${file.name} — try saving it as JPEG or PNG.`);
  }

  try {
    if (file.type === "image/gif") {
      return { blob: file, ext: "gif", width: bitmap.width, height: bitmap.height };
    }

    const scale = Math.min(1, MAX_EDGE / Math.max(bitmap.width, bitmap.height));
    const width = Math.max(1, Math.round(bitmap.width * scale));
    const height = Math.max(1, Math.round(bitmap.height * scale));

    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext("2d");
    if (!ctx) throw new Error("This browser can't process images.");
    ctx.imageSmoothingQuality = "high";
    ctx.drawImage(bitmap, 0, 0, width, height);

    const webp = await canvasToBlob(canvas, "image/webp", 0.86);
    if (webp && webp.type === "image/webp") return { blob: webp, ext: "webp", width, height };

    const jpeg = await canvasToBlob(canvas, "image/jpeg", 0.88);
    if (jpeg) return { blob: jpeg, ext: "jpg", width, height };
    throw new Error(`Couldn't encode ${file.name}.`);
  } finally {
    bitmap.close();
  }
}

export async function uploadImage(file: File): Promise<InspirationItem> {
  const sb = requireClient();
  const { blob, ext, width, height } = await prepareImage(file);
  const path = `${new Date().getUTCFullYear()}/${crypto.randomUUID()}.${ext}`;

  const up = await sb.storage.from(BUCKET).upload(path, blob, {
    contentType: blob.type || `image/${ext}`,
    cacheControl: "31536000",
    upsert: false,
  });
  if (up.error) throw up.error;

  const row = await sb
    .from(TABLE)
    .insert({ storage_path: path, width, height })
    .select(COLUMNS)
    .single();
  if (row.error) {
    // Don't leave an orphaned file behind if the row was refused.
    await sb.storage.from(BUCKET).remove([path]);
    throw row.error;
  }
  return row.data as InspirationItem;
}

export async function updateBlurb(id: string, blurb: string): Promise<void> {
  const text = blurb.trim().slice(0, MAX_BLURB_LENGTH);
  const { error } = await requireClient().from(TABLE).update({ blurb: text }).eq("id", id);
  if (error) throw error;
}

export async function deleteItem(item: InspirationItem): Promise<void> {
  const sb = requireClient();
  const { error } = await sb.from(TABLE).delete().eq("id", item.id);
  if (error) throw error;
  // The row is what the page reads, so it goes first; a leftover file is
  // invisible, a row pointing at a missing file is a broken image.
  await sb.storage.from(BUCKET).remove([item.storage_path]);
}
