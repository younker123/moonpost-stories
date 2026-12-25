# 문해력상승 이야기 저장소

**2.2.0 이상**의 새 이야기 추가, 표지 교체, 섹션 구성, 순서 변경 방법은 [원격 책장 관리](SHELF.md)를 참고하세요. 이 책장은 이미 배포되어 있습니다. [책장 설정](content/shelf/index.json)과 [이야기 폴더](content)를 수정하면 자동으로 게시됩니다.

## 기존 편집기와 별도 저장소를 사용하는 경우


GitHub Free의 공개 저장소에서 GitHub Pages를 사용할 수 있습니다. 공개 저장소의 대본·그림·음성은 누구나 열 수 있습니다. 아이 이름이나 녹음이 들어간 자료는 공개 범위를 먼저 결정해 주세요. 앱에는 GitHub 비밀번호나 토큰을 넣지 않습니다. [GitHub Pages 안내](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages)

**최초 한 번**

1. GitHub에서 본인 계정에 빈 공개 저장소(예: `moonpost-stories`)를 만들고 GitHub Desktop으로 복제합니다.
2. `outputs/깃허브-책장-시작파일.zip`을 풀어 **압축 안의 항목들**을 복제한 저장소의 맨 위에 복사합니다. `.github`, `content`, `tool`이 나란히 보여야 합니다. GitHub Desktop에서 변경 내용을 기본 브랜치 `main`에 커밋하고 **Push origin**을 누릅니다. 압축에는 공개용 자료만 담았습니다.
3. 저장소 웹 화면에서 **Settings → Pages → Build and deployment → Source → GitHub Actions**를 선택합니다.
4. **Actions → 이야기 책장 게시 → Run workflow**에서 `main`을 선택해 실행합니다. **deploy**가 녹색으로 끝나면 **Settings → Pages**의 사이트 주소를 복사합니다. 이 배포는 앱이 읽는 데이터 파일을 제공합니다. 사이트 첫 화면 대신 주소 뒤에 **`/catalog.json`**을 붙여 브라우저에서 제목 두 개가 보이는지 확인합니다.
5. 휴대폰 앱 오른쪽 위 **부모 설정**에 그 주소 전체를 붙이고 **연결하기**를 누릅니다. 예시 형식은 `https://아이디.github.io/moonpost-stories/catalog.json`입니다. 연결되면 **바람이 데려간 리본 → 받아서 읽기**를 눌러 보세요. 한 번 받은 이야기는 비행기 모드에서도 읽을 수 있습니다. [GitHub Pages의 워크플로 설정](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)

**다음 이야기부터**

1. PC 브라우저에서 `tool/이야기편집기.html`을 엽니다. 제목, 소개, 대사를 쓰고 장면마다 말하는 캐릭터와 다음 장면을 정합니다. **선택지 추가**로 대사를 분기할 수 있습니다. **배경만**을 선택하면 직접 올린 그림을 캐릭터 없이 보여 줍니다.
2. 가족 목소리를 쓰려면 휴대폰 녹음기로 대사 한 줄씩 녹음해 각 장면에 첨부합니다. MP3, M4A, WAV를 지원합니다. 앱 기본 음성은 서로 다른 음색으로 미리 생성한 한국어 합성 음성이며, 첨부한 사람의 녹음은 그대로 재생합니다.
3. **이야기 파일 저장**을 누릅니다. 편집기에서 첨부한 그림과 음성이 해당 JSON에 들어갑니다. GitHub 웹에서 저장소 **content → Add file → Upload files**에 이 JSON 한 개를 올리고 `main`에 커밋합니다. SDK 설치와 앱 재빌드는 필요하지 않습니다.
4. 게시 작업이 성공한 뒤 휴대폰에서 앱을 다시 열거나 책장의 새로고침을 누릅니다. 새로 보이는 편의 **받아서 읽기**를 누릅니다. 기존 편집기 파일을 고칠 때는 같은 ID와 파일명을 유지하고 **판 번호**를 올립니다. 앱에는 **새 판 받기**가 표시됩니다.

기본 제공 예시는 `content/moon-letter/story.json`, `content/ribbon/story.json`과 각 폴더의 `audio/`로 구성됩니다. 이 두 편을 수정할 때는 그 자리에서 원본을 갱신하세요. 같은 ID의 이야기를 두 곳에 올리면 게시 도구가 중복을 알려 줍니다. 편집기에서 다른 이야기의 바탕으로 사용하려면 새 ID를 정하고 음성을 다시 첨부하세요.

