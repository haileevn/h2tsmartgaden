export async function checkFlashAccess(
  releaseId?: string,
  boardId?: string,
): Promise<{ allowed: boolean; can_manage?: boolean }> {
  const response = await fetch(
    `/api/v1/firmware/${releaseId ? "authorize" : "access"}`,
    {
      method: releaseId ? "POST" : "GET",
      credentials: "include",
      cache: "no-store",
      headers: { "Content-Type": "application/json" },
      ...(releaseId ? { body: JSON.stringify({ release_id: releaseId, ...(boardId?{board_id:boardId}:{}) }) } : {}),
    },
  );
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw Error(
      body.detail ||
        (response.status === 401
          ? "Phiên đăng nhập đã hết hạn. Đăng nhập lại để sử dụng flash."
          : "Admin đã thu hồi hoặc chưa cấp quyền nạp firmware cho tài khoản này."),
    );
  }
  return response.json();
}
