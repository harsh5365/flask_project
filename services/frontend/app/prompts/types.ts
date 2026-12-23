export type Message = { role: "system" | "user" | "assistant"; content: string };
export type Prompt = {
  id: string;
  version: number;
  title: string;
  public: boolean;
  messages: Message[];
  tags: string[];
  note: string | null;
};

export function libraryItem({ id, title, tags, version, public: shared }: Prompt) {
  return { id, title, tags, version, public: shared };
}

export type LibraryItem = ReturnType<typeof libraryItem>;

export type LibraryState = {
  owned: boolean;
  saved_in: string[];
  stars: number;
  starred: boolean;
  reported_versions: number[];
};

export type Discovery = {
  items: (LibraryItem & {
    creator: string | null;
    category: string | null;
    stars: number;
    runs: number;
    trending: number;
  })[];
  creators: string[];
  collections: string[];
  categories: string[];
  degraded: boolean;
};
