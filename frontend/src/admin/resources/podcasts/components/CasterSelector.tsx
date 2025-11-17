import React from 'react';
import {
  ReferenceInput,
  SelectInput,
  ReferenceArrayInput,
  SelectArrayInput,
} from 'react-admin';

interface CasterSelectorProps {
  source: string;
  label: string;
  multiple?: boolean;
  helperText?: string;
}

/**
 * Caster selector component supporting single or multi-select
 */
export const CasterSelector: React.FC<CasterSelectorProps> = ({
  source,
  label,
  multiple = false,
  helperText,
}) => {
  if (multiple) {
    return (
      <ReferenceArrayInput
        source={source}
        reference="casters"
        label={label}
      >
        <SelectArrayInput
          optionText="name"
          helperText={helperText}
          fullWidth
        />
      </ReferenceArrayInput>
    );
  }

  return (
    <ReferenceInput
      source={source}
      reference="casters"
      label={label}
    >
      <SelectInput
        optionText="name"
        helperText={helperText}
        fullWidth
      />
    </ReferenceInput>
  );
};
