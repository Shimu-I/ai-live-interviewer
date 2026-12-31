import { useQuery } from "@tanstack/react-query";
import { useEffect } from "react";
import { api } from "../api/client";

export const useMe = () => useQuery({ queryKey: ["me"], queryFn: api.me, staleTime: 5 * 60_000 });
export const useOptions = () => useQuery({ queryKey: ["options"], queryFn: api.options, staleTime: Infinity });

export function useTitle(title: string) {
  useEffect(() => {
    document.title = `${title} · AI Live Interviewer`;
  }, [title]);
}
