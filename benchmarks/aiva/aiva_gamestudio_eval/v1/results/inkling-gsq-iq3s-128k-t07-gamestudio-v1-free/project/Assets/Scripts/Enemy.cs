using UnityEngine;

/// <summary>Geometric drones: chaser, dart, weaver, tank, shooter.</summary>
public class Enemy : MonoBehaviour
{
    public EnemyType type;
    public float hp;
    public float maxHp;
    public float speed;
    public float damage;
    public float radius = 0.45f;
    public float scoreValue = 10;
    public float fireTimer = 0f;
    public float wobbleTimer = 0f;
    public float wobbleSeed;
    public float hitFlash = 0f;

    SpriteRenderer _renderer;
    GameManager _gm;

    public static Enemy Spawn(EnemyType type, Vector2 pos, float hpScale, float speedScale)
    {
        var go = new GameObject("Enemy_" + type);
        var e = go.AddComponent<Enemy>();
        e.type = type;
        e._gm = GameManager.Instance;
        e.wobbleSeed = Random.value * 100f;

        switch (type)
        {
            case EnemyType.Chaser:
                e.maxHp = e.hp = 30f * hpScale;
                e.speed = 2.6f * speedScale;
                e.damage = 12f;
                e.radius = 0.45f;
                e.scoreValue = 10;
                break;
            case EnemyType.Dart:
                e.maxHp = e.hp = 16f * hpScale;
                e.speed = 4.6f * speedScale;
                e.damage = 8f;
                e.radius = 0.32f;
                e.scoreValue = 15;
                break;
            case EnemyType.Weaver:
                e.maxHp = e.hp = 24f * hpScale;
                e.speed = 3.1f * speedScale;
                e.damage = 10f;
                e.radius = 0.4f;
                e.scoreValue = 20;
                break;
            case EnemyType.Tank:
                e.maxHp = e.hp = 90f * hpScale;
                e.speed = 1.6f * speedScale;
                e.damage = 18f;
                e.radius = 0.65f;
                e.scoreValue = 40;
                break;
            case EnemyType.Shooter:
                e.maxHp = e.hp = 34f * hpScale;
                e.speed = 2.2f * speedScale;
                e.damage = 10f;
                e.radius = 0.42f;
                e.scoreValue = 30;
                break;
        }

        e.damage *= _gm != null ? _gm.DiffDamage() : 1f;

        e._renderer = go.AddComponent<SpriteRenderer>();
        e._renderer.sprite = SpriteFactory.EnemySprite(type);
        e._renderer.sortingOrder = 5;
        float scale = e.radius / 0.45f;
        go.transform.localScale = new Vector3(scale, scale, 1f);
        go.transform.position = new Vector3(pos.x, 0f, pos.y);
        return e;
    }

    void Update()
    {
        if (_gm == null || _gm.state != GameManager.State.Playing) return;
        if (Player.Instance == null) return;

        Vector2 pos = new Vector2(transform.position.x, transform.position.z);
        Vector2 target = new Vector2(Player.Instance.transform.position.x, Player.Instance.transform.position.z);
        Vector2 dir = target - pos;
        float dist = dir.magnitude;
        Vector2 norm = dist > 0.01f ? dir / dist : Vector2.right;

        Vector2 move = norm;

        if (type == EnemyType.Dart)
        {
            // Dash: bursts of speed
            wobbleTimer += Time.deltaTime;
            float burst = Mathf.Sin(wobbleTimer * 3f + wobbleSeed) > 0f ? 1.9f : 0.45f;
            move = norm * burst;
        }
        else if (type == EnemyType.Weaver)
        {
            // Sinusoidal strafe
            wobbleTimer += Time.deltaTime;
            float s = Mathf.Sin(wobbleTimer * 3.5f + wobbleSeed);
            Vector2 perp = new Vector2(-norm.y, norm.x);
            move = norm + perp * s * 1.1f;
        }
        else if (type == EnemyType.Shooter)
        {
            // Keep distance ~6 units, strafe
            if (dist < 5f) move = -norm;
            else if (dist > 7.5f) move = norm;
            else move = new Vector2(-norm.y, norm.x) * Mathf.Sign(Mathf.Sin(wobbleTimer + wobbleSeed));
            wobbleTimer += Time.deltaTime;
            fireTimer -= Time.deltaTime;
            if (fireTimer <= 0f && dist < 11f)
            {
                fireTimer = 1.6f;
                EnemyShoot(norm);
            }
        }

        transform.position += new Vector3(move.x, 0f, move.y) * speed * Time.deltaTime;

        // Clamp to arena
        float half = 11.2f;
        Vector3 p = transform.position;
        p.x = Mathf.Clamp(p.x, -half, half);
        p.z = Mathf.Clamp(p.z, -half, half);
        transform.position = p;

        // Face player
        float ang = Mathf.Atan2(dir.y, dir.x) * Mathf.Rad2Deg;
        transform.rotation = Quaternion.Euler(0f, 0f, -ang);

        // Hit flash decay
        if (hitFlash > 0f)
        {
            hitFlash -= Time.deltaTime;
            if (hitFlash <= 0f) _renderer.color = Color.white;
            else _renderer.color = new Color(1f, 1f, 1f, 1f);
        }

        // Collision with player
        if (dist < radius + 0.4f)
        {
            Player.Instance.TakeDamage(damage * Time.deltaTime * 3f + damage * 0.35f);
            // Push enemy back slightly so it doesn't stick
            transform.position -= new Vector3(norm.x, 0f, norm.y) * 0.35f;
        }
    }

    void EnemyShoot(Vector2 norm)
    {
        Vector3 from = transform.position;
        Projectile.Spawn(from, new Vector2(norm.x, norm.y), 7f, 10f, 0, false);
        AudioManager.Instance?.Hit();
    }

    public void TakeDamage(float amount)
    {
        hp -= amount;
        hitFlash = 0.08f;
        _renderer.color = Color.white;
        AudioManager.Instance?.Hit();
        if (hp <= 0f) Die();
    }

    void Die()
    {
        if (_gm != null)
        {
            _gm.AddScore(scoreValue);
            _gm.AddKill();
        }
        Particle.Burst(transform.position, SpriteFactory.ParticleSprite(), 10, new Color(1f, 0.6f, 0.3f), 3.5f);
        AudioManager.Instance?.Explosion();
        // Drop pickup
        float roll = Random.value;
        if (roll < 0.22f) Pickup.Spawn(transform.position, true);
        else if (roll < 0.45f) Pickup.Spawn(transform.position, false);
        Destroy(gameObject);
    }
}
