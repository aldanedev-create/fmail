import { useDropzone } from 'react-dropzone'

interface Props {
  onFiles: (files: File[]) => void
  disabled?: boolean
}

export function AttachmentDropzone({ onFiles, disabled }: Props) {
  const { getRootProps, getInputProps } = useDropzone({ onDrop: onFiles, disabled })
  return (
    <div {...getRootProps()} data-testid="dropzone">
      <input {...getInputProps()} aria-label="Attach files" />
      <p>Drop files here or click to attach</p>
    </div>
  )
}
