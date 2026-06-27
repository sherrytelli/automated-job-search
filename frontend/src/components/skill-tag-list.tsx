"use client";

import { useState } from "react";
import { useAddSkills, useReplaceSkills } from "@/lib/hooks";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { X, Plus, Loader2 } from "lucide-react";

interface SkillTagListProps {
  skills: string[];
  editable?: boolean;
}

export default function SkillTagList({ skills, editable = false }: SkillTagListProps) {
  const [tags, setTags] = useState(skills);
  const [newSkill, setNewSkill] = useState("");
  const addSkills = useAddSkills();
  const replaceSkills = useReplaceSkills();

  const handleAdd = () => {
    const skill = newSkill.trim();
    if (!skill || tags.includes(skill)) return;

    setTags((prev) => [...prev, skill]);
    setNewSkill("");
    addSkills.mutate([skill]);
  };

  const handleRemove = (skill: string) => {
    const updated = tags.filter((s) => s !== skill);
    setTags(updated);
    replaceSkills.mutate(updated);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter") {
      e.preventDefault();
      handleAdd();
    }
  };

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap gap-2">
        {tags.map((skill) => (
          <span
            key={skill}
            className="inline-flex items-center gap-1 rounded-md bg-primary/10 px-2.5 py-1 text-sm font-medium text-primary"
          >
            {skill}
            {editable && (
              <button
                onClick={() => handleRemove(skill)}
                className="ml-0.5 rounded-full hover:bg-primary/20 p-0.5"
              >
                <X className="h-3 w-3" />
              </button>
            )}
          </span>
        ))}
      </div>
      {editable && (
        <div className="flex gap-2">
          <Input
            value={newSkill}
            onChange={(e) => setNewSkill(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Add a skill..."
            className="h-8 max-w-xs text-sm"
          />
          <Button
            size="sm"
            variant="outline"
            onClick={handleAdd}
            disabled={!newSkill.trim() || addSkills.isPending}
          >
            {addSkills.isPending ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <Plus className="h-3.5 w-3.5" />
            )}
          </Button>
        </div>
      )}
    </div>
  );
}
