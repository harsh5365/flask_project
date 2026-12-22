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
