import { useCallback, useEffect, useState } from "react";
import {
  validateImageDimensions,
  validateImageFile,
  validateVideoFile,
  validateVideoMetadata,
} from "../lib/mediaValidation";

/**
 * Manage local file selection, usability validation, metadata, and object URL revocation.
 * Never persists media to localStorage, sessionStorage, or IndexedDB.
 */
export function useMediaUpload(kind) {
  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [metadata, setMetadata] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!file) {
      setPreviewUrl(null);
      return undefined;
    }
    const objectUrl = URL.createObjectURL(file);
    setPreviewUrl(objectUrl);
    return () => {
      URL.revokeObjectURL(objectUrl);
    };
  }, [file]);

  const selectFile = useCallback(
    (candidate) => {
      setMetadata(null);
      const check =
        kind === "image" ? validateImageFile(candidate) : validateVideoFile(candidate);
      if (!check.ok) {
        setFile(null);
        setError(check.error);
        return false;
      }
      setError(null);
      setFile(candidate);
      return true;
    },
    [kind]
  );

  const clearFile = useCallback(() => {
    setFile(null);
    setMetadata(null);
    setError(null);
  }, []);

  const handleMetadataLoaded = useCallback(
    (loaded) => {
      const check =
        kind === "image"
          ? validateImageDimensions(loaded.width, loaded.height)
          : validateVideoMetadata(loaded);
      if (!check.ok) {
        setFile(null);
        setMetadata(null);
        setError(check.error);
        return;
      }
      setMetadata(loaded);
    },
    [kind]
  );

  const handleMetadataError = useCallback(() => {
    setFile(null);
    setMetadata(null);
    setError(
      kind === "image"
        ? "Unable to decode the selected image for local preview."
        : "Unable to read metadata from the selected MP4 video."
    );
  }, [kind]);

  return {
    file,
    previewUrl,
    metadata,
    error,
    selectFile,
    clearFile,
    handleMetadataLoaded,
    handleMetadataError,
  };
}
