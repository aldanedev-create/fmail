import { useDropzone } from 'react-dropzone'

interface Props {
  onFiles: (files: File[]) => void
  disabled?: boolean
}

export function AttachmentDropzone({ onFiles, disabled }: Props) {
  const { getRootProps, getInputProps } = useDropzone({ onDrop: onFiles, disabled })
  return (
    <div
      {...getRootProps()}
      data-testid="dropzone"
      className="border border-2 border-dashed rounded p-3 text-center text-muted mb-2"
    >
      <input {...getInputProps()} aria-label="Attach files" />
      <p className="mb-0 small">Drop files here or click to attach</p>
    </div>
  )
}
