<?php
session_start();
header("Content-Type: text/html; charset=UTF-8");

$ADMIN_PASS = 'hunters2026!';
$DB = new mysqli('127.0.0.1', 'root', 'fk0quOFR@On2', 'gnuboard');
$DB->set_charset('utf8mb4');

if ($_POST['action'] === 'login') {
    if ($_POST['password'] === $ADMIN_PASS) $_SESSION['auth'] = true;
    else $error = '비밀번호가 틀렸습니다.';
}
if ($_POST['action'] === 'logout') { session_destroy(); header('Location: admin.php'); exit; }

// 유머 발행
if ($_SESSION['auth'] && $_POST['action'] === 'post') {
    $ids = $_POST['ids'] ?? [];
    foreach ($ids as $id) {
        $id = intval($id);
        $row = $DB->query("SELECT * FROM bot_queue WHERE id=$id AND status='pending'")->fetch_assoc();
        if (!$row) continue;
        $subject = $DB->real_escape_string($row['subject']);
        $content = $DB->real_escape_string($row['content']);
        $bo_table = $DB->real_escape_string($row['bo_table']);
        preg_match('/<img src="([^"]+)"/', $row['content'], $tm);
        $thumb = $DB->real_escape_string($tm[1] ?? '');
        $DB->query("INSERT INTO g5_write_{$bo_table}
            (wr_num,wr_reply,wr_parent,wr_is_comment,wr_comment,wr_comment_reply,
             ca_name,wr_option,wr_subject,wr_content,wr_seo_title,
             wr_link1,wr_link2,wr_link1_hit,wr_link2_hit,wr_hit,wr_good,wr_nogood,
             mb_id,wr_password,wr_name,wr_email,wr_homepage,
             wr_datetime,wr_file,wr_last,wr_ip,
             wr_facebook_user,wr_twitter_user,
             wr_1,wr_2,wr_3,wr_4,wr_5,wr_6,wr_7,wr_8,wr_9,wr_10,as_tag,as_thumb)
            VALUES(
                (SELECT IFNULL(MIN(wr_num),0)-1 FROM g5_write_{$bo_table} t),
                '','0','0','0','','','html1','$subject','$content','',
                '','',0,0,0,0,0,
                'admin','','슬롯헌터스','','',NOW(),0,NOW(),'127.0.0.1',
                '','','','','','','','','','','','','','$thumb')");
        $wr_id = $DB->insert_id;
        $DB->query("UPDATE g5_write_{$bo_table} SET wr_parent=$wr_id WHERE wr_id=$wr_id");
        $DB->query("INSERT INTO g5_board_new (bo_table,wr_id,mb_id,bn_datetime) VALUES ('$bo_table',$wr_id,'admin',NOW())");
        $DB->query("UPDATE bot_queue SET status='posted', posted_at=NOW() WHERE id=$id");
    }
    $msg = count($ids).'개 글이 발행됐습니다.';
}
if ($_SESSION['auth'] && $_POST['action'] === 'reject') {
    $ids = $_POST['ids'] ?? [];
    foreach ($ids as $id) $DB->query("UPDATE bot_queue SET status='rejected' WHERE id=".intval($id));
    $msg = count($ids).'개 글이 거절됐습니다.';
}

// 스케줄 등록
if ($_SESSION['auth'] && $_POST['action'] === 'add_schedule') {
    $publish_at = $DB->real_escape_string($_POST['publish_at']);
    $bo_table   = $DB->real_escape_string($_POST['bo_table']);
    $mb_id      = $DB->real_escape_string($_POST['mb_id']);
    $subject    = $DB->real_escape_string($_POST['subject']);
    $content    = $DB->real_escape_string($_POST['content']);
    $img_url    = '';

    if (!empty($_FILES['img']['tmp_name'])) {
        $ext = pathinfo($_FILES['img']['name'], PATHINFO_EXTENSION);
        $fname = md5(uniqid()).'.'.$ext;
        $savepath = '/opt/bitnami/apache/htdocs/data/file/humor/'.$fname;
        move_uploaded_file($_FILES['img']['tmp_name'], $savepath);
        $img_url = '/data/file/humor/'.$fname;
    } elseif (!empty($_POST['img_url'])) {
        $img_url = $DB->real_escape_string($_POST['img_url']);
    }

    $DB->query("INSERT INTO bot_schedule (publish_at,bo_table,mb_id,subject,content,img_url) VALUES ('$publish_at','$bo_table','$mb_id','$subject','$content','$img_url')");
    header('Location: admin.php?tab=free&msg=ok'); exit;
}

// 스케줄 삭제
if ($_SESSION['auth'] && $_POST['action'] === 'del_schedule') {
    $id = intval($_POST['id']);
    $DB->query("DELETE FROM bot_schedule WHERE id=$id");
    $msg = '삭제됐습니다.';
}

// 데이터 조회
$pending = [];
$schedules = [];
if ($_SESSION['auth']) {
    $res = $DB->query("SELECT * FROM bot_queue WHERE status='pending' ORDER BY source_site, recomd DESC");
    while ($row = $res->fetch_assoc()) $pending[] = $row;
    $res2 = $DB->query("SELECT s.*, m.mb_nick FROM bot_schedule s LEFT JOIN g5_member m ON s.mb_id=m.mb_id WHERE s.status='waiting' ORDER BY s.publish_at ASC");
    while ($row = $res2->fetch_assoc()) $schedules[] = $row;
    $members = [];
    $res3 = $DB->query("SELECT mb_id, mb_nick FROM g5_member WHERE mb_id LIKE 'c0%' OR mb_id='admin' ORDER BY mb_id");
    while ($row = $res3->fetch_assoc()) $members[] = $row;
}

$tab = $_GET['tab'] ?? 'humor';
?>
<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>슬롯헌터스 봇 관리자</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Apple SD Gothic Neo',sans-serif;background:#1a1a2e;color:#eee;min-height:100vh}
.header{background:#16213e;padding:15px 20px;display:flex;justify-content:space-between;align-items:center;border-bottom:2px solid #e94560}
.header h1{color:#e94560;font-size:18px}
.tabs{display:flex;background:#16213e;border-bottom:1px solid #333}
.tab{padding:12px 24px;cursor:pointer;font-size:14px;font-weight:bold;color:#888;border-bottom:3px solid transparent}
.tab.active{color:#e94560;border-bottom-color:#e94560}
.container{max-width:1100px;margin:0 auto;padding:20px}
.login-box{max-width:400px;margin:100px auto;background:#16213e;padding:40px;border-radius:10px;border:1px solid #e94560}
.login-box h2{text-align:center;margin-bottom:20px;color:#e94560}
input[type=password],input[type=text],input[type=datetime-local],select,textarea{width:100%;padding:10px;margin:6px 0;background:#0f3460;border:1px solid #444;border-radius:5px;color:#fff;font-size:14px}
textarea{height:120px;resize:vertical}
.btn{padding:9px 18px;border:none;border-radius:5px;cursor:pointer;font-size:13px;font-weight:bold}
.btn-primary{background:#e94560;color:#fff}
.btn-success{background:#28a745;color:#fff}
.btn-danger{background:#dc3545;color:#fff}
.btn-sm{padding:5px 10px;font-size:12px}
.msg{background:#28a745;padding:10px 15px;border-radius:5px;margin:10px 0}
.error{background:#dc3545;padding:10px 15px;border-radius:5px;margin:10px 0}
.toolbar{display:flex;gap:10px;align-items:center;margin:15px 0;flex-wrap:wrap}
.post-card{background:#16213e;border-radius:8px;margin:8px 0;padding:12px;border:1px solid #333;display:flex;gap:12px;align-items:flex-start}
.post-card:hover{border-color:#e94560}
.post-card input[type=checkbox]{width:18px;height:18px;margin-top:3px;flex-shrink:0}
.post-thumb{width:100px;flex-shrink:0}
.post-thumb img{width:100%;border-radius:5px}
.post-info{flex:1;min-width:0}
.post-title{font-size:14px;font-weight:bold;margin-bottom:6px;color:#fff}
.post-meta{font-size:11px;color:#888;margin-bottom:6px}
.recomd{color:#e94560;font-weight:bold}
.preview-btn{font-size:11px;color:#4fc3f7;cursor:pointer;text-decoration:underline}
.empty{text-align:center;padding:50px;color:#888}
.select-all{color:#4fc3f7;cursor:pointer;text-decoration:underline;font-size:13px}
.badge{background:#e94560;color:#fff;padding:2px 7px;border-radius:10px;font-size:12px}
.modal{display:none;position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,0.8);z-index:1000;overflow-y:auto}
.modal-content{background:#16213e;max-width:700px;margin:40px auto;padding:20px;border-radius:10px;position:relative}
.modal-close{position:absolute;top:10px;right:15px;font-size:22px;cursor:pointer;color:#888}
.form-box{background:#16213e;border-radius:8px;padding:20px;margin-bottom:20px;border:1px solid #333}
.form-box h3{margin-bottom:15px;color:#e94560;font-size:15px}
.form-row{display:grid;grid-template-columns:1fr 1fr;gap:10px}
label{font-size:12px;color:#aaa;display:block;margin-top:8px}
.sch-table{width:100%;border-collapse:collapse;font-size:13px}
.sch-table th{background:#0f3460;padding:8px;text-align:left;border-bottom:1px solid #333}
.sch-table td{padding:8px;border-bottom:1px solid #222;vertical-align:middle}
.sch-table tr:hover td{background:#1e2a4a}
@media(max-width:600px){.form-row{grid-template-columns:1fr}.post-thumb{width:70px}}
</style>
</head>
<body>
<?php if (!$_SESSION['auth']): ?>
<div class="container">
<div class="login-box">
    <h2>봇 관리자</h2>
    <?php if ($error): ?><div class="error"><?=$error?></div><?php endif; ?>
    <form method="post">
        <input type="hidden" name="action" value="login">
        <input type="password" name="password" placeholder="비밀번호 입력" autofocus>
        <button type="submit" class="btn btn-primary" style="width:100%;margin-top:10px">로그인</button>
    </form>
</div>
</div>
<?php else: ?>
<div class="header">
    <h1>슬롯헌터스 봇 관리자</h1>
    <div style="display:flex;gap:10px;align-items:center">
        <form method="post" style="margin:0"><input type="hidden" name="action" value="logout"><button class="btn btn-sm btn-danger">로그아웃</button></form>
    </div>
</div>

<div class="tabs">
    <a href="?tab=humor" class="tab <?=$tab==='humor'?'active':''?>">유머게시판 <span class="badge"><?=count($pending)?></span></a>
    <a href="?tab=free" class="tab <?=$tab==='free'?'active':''?>">자유게시판 <span class="badge"><?=count($schedules)?></span></a>
</div>

<div class="container">
<?php if ($msg): ?><div class="msg"><?=$msg?></div><?php endif; ?>

<?php if ($tab === 'humor'): ?>
<!-- 유머게시판 탭 -->
<form method="post" id="mainForm">
    <div class="toolbar">
        <span class="select-all" onclick="toggleAll(true)">전체선택</span>
        <span class="select-all" onclick="toggleAll(false)">전체해제</span>
        <button type="submit" name="action" value="post" class="btn btn-success" onclick="return confirm('선택한 글을 발행할까요?')">선택 발행</button>
        <button type="submit" name="action" value="reject" class="btn btn-danger" onclick="return confirm('선택한 글을 거절할까요?')">선택 거절</button>
    </div>
    <?php if (empty($pending)): ?>
    <div class="empty">대기중인 글이 없습니다.<br><small>매일 09:00에 자동 수집됩니다.</small></div>
    <?php else: ?>
    <?php
    $grouped = [];
    foreach ($pending as $p) {
        $site = $p['source_site'] ?: '기타';
        $grouped[$site][] = $p;
    }
    ?>
    <?php foreach ($grouped as $site => $posts): ?>
    <div style="margin:20px 0 8px 0;padding:8px 14px;background:#0f3460;border-left:4px solid #e94560;font-weight:bold;color:#e94560;font-size:14px;display:flex;justify-content:space-between;align-items:center;">
        <span><?=htmlspecialchars($site)?> <span style="color:#aaa;font-weight:normal;font-size:12px;"><?=count($posts)?>개</span></span>
        <span>
            <span class="select-all" style="font-size:12px" onclick="toggleSite('<?=htmlspecialchars($site)?>', true)">전체선택</span>
            &nbsp;
            <span class="select-all" style="font-size:12px" onclick="toggleSite('<?=htmlspecialchars($site)?>', false)">해제</span>
        </span>
    </div>
    <?php foreach ($posts as $p): ?>
    <?php preg_match('/<img src="([^"]+)"/', $p['content'], $m); $thumb = $m[1] ?? ''; ?>
    <div class="post-card" data-site="<?=htmlspecialchars($p['source_site'])?>">
        <input type="checkbox" name="ids[]" value="<?=$p['id']?>">
        <?php if ($thumb): ?>
        <div class="post-thumb"><img src="<?=htmlspecialchars($thumb)?>" onerror="this.style.display='none'"></div>
        <?php endif; ?>
        <div class="post-info">
            <div class="post-title"><?=htmlspecialchars($p['subject'])?></div>
            <div class="post-meta">
                <?=$p['created_at']?> &nbsp;|&nbsp;
                <span class="recomd">추천 <?=$p['recomd']?>개</span> &nbsp;|&nbsp;
                <?php if ($p['source_url']): ?><a href="<?=htmlspecialchars($p['source_url'])?>" target="_blank" style="color:#4fc3f7">원본보기</a><?php endif; ?>
            </div>
            <span class="preview-btn" onclick="showPreview(`<?=addslashes(htmlspecialchars($p['content']))?>`)">본문 미리보기</span>
        </div>
    </div>
    <?php endforeach; ?>
    <?php endforeach; ?>
    <?php endif; ?>
</form>

<?php elseif ($tab === 'free'): ?>
<!-- 자유게시판 탭 -->
<div class="form-box">
    <h3>새 글 스케줄 등록</h3>
    <form method="post" enctype="multipart/form-data">
        <input type="hidden" name="action" value="add_schedule">
        <div class="form-row">
            <div>
                <label>발행 시간</label>
                <input type="datetime-local" name="publish_at" required>
            </div>
            <div>
                <label>게시판</label>
                <select name="bo_table">
                    <option value="free">자유게시판</option>
                    <option value="humor">유머게시판</option>
                    <option value="review">슬롯후기</option>
                    <option value="best">베스트후기</option>
                    <option value="analysis">슬롯리뷰</option>
                </select>
            </div>
        </div>
        <div class="form-row">
            <div>
                <label>작성자 아이디</label>
                <select name="mb_id">
                    <?php foreach ($members as $m): ?>
                    <option value="<?=$m['mb_id']?>"><?=$m['mb_id']?> (<?=$m['mb_nick']?>)</option>
                    <?php endforeach; ?>
                </select>
            </div>
            <div>
                <label>제목</label>
                <input type="text" name="subject" placeholder="제목 입력" required>
            </div>
        </div>
        <label>본문</label>
        <textarea name="content" placeholder="본문 내용 입력"></textarea>
        <div class="form-row">
            <div>
                <label>이미지 업로드</label>
                <input type="file" name="img" accept="image/*" style="background:none;border:none;padding:5px 0">
            </div>
            <div>
                <label>또는 이미지 URL</label>
                <input type="text" name="img_url" placeholder="https://...">
            </div>
        </div>
        <button type="submit" class="btn btn-primary" style="margin-top:12px;width:100%">스케줄 등록</button>
    </form>
</div>

<h3 style="margin-bottom:10px;font-size:14px;color:#aaa">대기중인 스케줄 (<?=count($schedules)?>개)</h3>
<?php if (empty($schedules)): ?>
<div class="empty">등록된 스케줄이 없습니다.</div>
<?php else: ?>
<table class="sch-table">
    <tr><th>발행시간</th><th>게시판</th><th>작성자</th><th>제목</th><th>이미지</th><th>삭제</th></tr>
    <?php foreach ($schedules as $s): ?>
    <tr>
        <td><?=$s['publish_at']?></td>
        <td><?=$s['bo_table']?></td>
        <td><?=$s['mb_nick']?>(<?=$s['mb_id']?>)</td>
        <td><?=htmlspecialchars(mb_substr($s['subject'],0,20))?></td>
        <td><?=$s['img_url']?'O':'X'?></td>
        <td>
            <form method="post" style="margin:0" onsubmit="return confirm('삭제할까요?')">
                <input type="hidden" name="action" value="del_schedule">
                <input type="hidden" name="id" value="<?=$s['id']?>">
                <button type="submit" class="btn btn-sm btn-danger">삭제</button>
            </form>
        </td>
    </tr>
    <?php endforeach; ?>
</table>
<?php endif; ?>
<?php endif; ?>
</div>

<div class="modal" id="previewModal">
    <div class="modal-content">
        <span class="modal-close" onclick="closePreview()">X</span>
        <div id="previewContent"></div>
    </div>
</div>

<script>
function toggleAll(v){document.querySelectorAll('input[type=checkbox]').forEach(c=>c.checked=v)}
function toggleSite(site,v){document.querySelectorAll('.post-card[data-site="'+site+'"] input[type=checkbox]').forEach(c=>c.checked=v)}

function toggleSite(site,v){document.querySelectorAll('.post-card[data-site="'+site+'"] input[type=checkbox]').forEach(c=>c.checked=v)}
function showPreview(content){document.getElementById('previewContent').innerHTML=content;document.getElementById('previewModal').style.display='block'}
function closePreview(){document.getElementById('previewModal').style.display='none'}
</script>
<?php endif; ?>
</body>
</html>
