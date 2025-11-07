import React, { Fragment } from 'react';
import {
  BulkDeleteButton,
  BulkUpdateButton,
  useListContext,
  useNotify,
  useRefresh,
  useUnselectAll,
} from 'react-admin';

/**
 * Bulk actions for podcast list
 */
export const PodcastBulkActions: React.FC = () => {
  const { selectedIds } = useListContext();
  const notify = useNotify();
  const refresh = useRefresh();
  const unselectAll = useUnselectAll('podcasts');

  const handleSuccess = (message: string) => {
    notify(message, { type: 'success' });
    refresh();
    unselectAll();
  };

  return (
    <Fragment>
      <BulkUpdateButton
        label="Archive Selected"
        data={{ status: 'archived' }}
        mutationMode="pessimistic"
        confirmTitle="Archive Podcasts"
        confirmContent={`Are you sure you want to archive ${selectedIds.length} podcast(s)?`}
        onSuccess={() => handleSuccess(`${selectedIds.length} podcast(s) archived`)}
      />
      <BulkUpdateButton
        label="Activate Selected"
        data={{ status: 'active' }}
        mutationMode="pessimistic"
        confirmTitle="Activate Podcasts"
        confirmContent={`Are you sure you want to activate ${selectedIds.length} podcast(s)?`}
        onSuccess={() => handleSuccess(`${selectedIds.length} podcast(s) activated`)}
      />
      <BulkDeleteButton
        mutationMode="pessimistic"
        confirmTitle="Delete Podcasts"
        confirmContent={`Are you sure you want to delete ${selectedIds.length} podcast(s)? This action cannot be undone.`}
        onSuccess={() => handleSuccess(`${selectedIds.length} podcast(s) deleted`)}
      />
    </Fragment>
  );
};
